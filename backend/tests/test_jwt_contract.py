from datetime import timedelta

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

pytestmark = pytest.mark.unit


def test_jwt_configuration():
    from config.jwt_config import load_jwt_config

    config = settings.SIMPLE_JWT
    assert config["ALGORITHM"] == "HS256"
    assert config["ACCESS_TOKEN_LIFETIME"] == timedelta(minutes=15)
    assert config["REFRESH_TOKEN_LIFETIME"] == timedelta(days=7)
    assert config["SIGNING_KEY"] != settings.SECRET_KEY
    assert config["LEEWAY"] == 0
    assert config["ROTATE_REFRESH_TOKENS"] is True
    assert config["BLACKLIST_AFTER_ROTATION"] is True
    assert config["UPDATE_LAST_LOGIN"] is False
    assert config["USER_ID_FIELD"] == "id"
    assert config["USER_ID_CLAIM"] == "user_id"
    assert config["AUTH_HEADER_TYPES"] == ("Bearer",)
    assert config["AUTH_TOKEN_CLASSES"] == (
        "rest_framework_simplejwt.tokens.AccessToken",
    )
    for missing in ("JWT_SIGNING_KEY", "JWT_ISSUER", "JWT_AUDIENCE"):
        env = dict(
            JWT_SIGNING_KEY="synthetic-key-0123456789-abcdefghijk",
            JWT_ISSUER="wms",
            JWT_AUDIENCE="api",
        )
        env.pop(missing)
        with pytest.raises(ImproperlyConfigured):
            load_jwt_config(env, settings.SECRET_KEY)


def claims():
    from uuid import uuid4

    from django.utils import timezone

    now = int(timezone.now().timestamp())
    return dict(
        user_id=str(uuid4()),
        sid=str(uuid4()),
        jti=uuid4().hex,
        iat=now,
        exp=now + 900,
        iss=settings.SIMPLE_JWT["ISSUER"],
        aud=settings.SIMPLE_JWT["AUDIENCE"],
        token_type="access",
    )


def signed(payload, *, algorithm="HS256", key=None):
    import json

    from jwt.api_jws import PyJWS

    # The supported JWS layer lets negative tests sign malformed claim types;
    # PyJWT's higher-level encoder itself rejects a non-string issuer.
    return PyJWS().encode(
        json.dumps(payload).encode(),
        key or settings.SIMPLE_JWT["SIGNING_KEY"],
        algorithm=algorithm,
    )


def test_valid_strict_claims():
    from apps.users.tokens import validate_token

    payload = claims()
    assert validate_token(signed(payload), "access") == payload


@pytest.mark.parametrize(
    "name", ["user_id", "sid", "jti", "iat", "exp", "iss", "aud", "token_type"]
)
def test_required_claims(name):
    from apps.users.tokens import InvalidToken, validate_token

    payload = claims()
    payload.pop(name)
    with pytest.raises(InvalidToken, match="Invalid credential"):
        validate_token(signed(payload), "access")


@pytest.mark.parametrize(
    "name,value",
    [
        ("user_id", "not-uuid"),
        ("user_id", None),
        ("sid", "not-uuid"),
        ("iss", None),
        ("aud", 42),
        ("iat", 1.5),
        ("exp", True),
        ("exp", 1.5),
        ("token_type", 42),
        ("sid", 12),
        ("jti", ""),
        ("jti", 3),
        ("iat", True),
        ("exp", "9999999999"),
        ("iss", "wrong"),
        ("aud", "wrong"),
        ("aud", ["warehouse-management-api"]),
        ("token_type", "refresh"),
        ("role", "ADMIN"),
        ("exp", 0),
        ("iat", 9999999999),
    ],
)
def test_invalid_claims(name, value):
    from apps.users.tokens import InvalidToken, validate_token

    payload = claims()
    payload[name] = value
    with pytest.raises(InvalidToken):
        validate_token(signed(payload), "access")


@pytest.mark.parametrize(
    "algorithm,key",
    [
        ("HS384", "unsupported-algorithm-test-key-0123456789-abcdefghijk-0123456789"),
        ("HS256", "wrong-independent-test-key-0123456789"),
    ],
)
def test_bad_signature_algorithm(algorithm, key):
    from apps.users.tokens import InvalidToken, validate_token

    with pytest.raises(InvalidToken):
        validate_token(signed(claims(), algorithm=algorithm, key=key), "access")


@pytest.mark.parametrize(
    "key",
    [
        "",
        "short",
        "x" * 64,
        "change-me-0123456789-abcdefghijk",
        "django-secret-0123456789-abcdefghijk",
    ],
)
def test_unsafe_configuration(key):
    from config.jwt_config import load_jwt_config

    with pytest.raises(ImproperlyConfigured):
        load_jwt_config(
            dict(JWT_SIGNING_KEY=key, JWT_ISSUER="wms", JWT_AUDIENCE="api"),
            "django-secret-0123456789-abcdefghijk",
        )


@pytest.mark.parametrize(
    "kind,expected", [("access", "refresh"), ("refresh", "access")]
)
def test_token_types_not_interchangeable(kind, expected):
    from apps.users.tokens import InvalidToken, validate_token

    payload = claims()
    payload["token_type"] = kind
    with pytest.raises(InvalidToken):
        validate_token(signed(payload), expected)


def test_tampered_payload_rejected():
    import base64
    import json

    from apps.users.tokens import InvalidToken, validate_token

    header, body, signature = signed(claims()).split(".")
    payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    payload["sid"] = "00000000-0000-0000-0000-000000000000"
    changed = (
        base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    )
    with pytest.raises(InvalidToken):
        validate_token(".".join([header, changed, signature]), "access")
