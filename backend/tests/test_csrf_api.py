"""Phase 2.2.1 HTTP contract and genuine middleware pairing."""

import hashlib
import secrets
from datetime import timedelta

import pytest
from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.db import transaction
from django.test import override_settings
from django.utils import timezone, translation
from django.utils.http import parse_http_date
from drf_spectacular.generators import SchemaGenerator
from rest_framework.exceptions import MethodNotAllowed, NotAcceptable
from rest_framework.test import APIClient
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.users.models import AuthSession, RevocationReason, User
from apps.users.services import create_session, revoke_session
from tests.test_jwt_contract import signed

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
URL = "/api/v1/auth/csrf/"
PROBE = "/__test__/csrf-probe/"


def bootstrap(client):
    response = client.get(URL, HTTP_ACCEPT="application/json")
    assert response.status_code == 200
    return response, response.json()["csrf_token"]


def snapshot():
    # Fingerprints avoid exposing persisted credentials in assertion diagnostics.
    return hashlib.sha256(
        repr(
            [
                list(model.objects.order_by("pk").values())
                for model in (
                    User,
                    AuthSession,
                    OutstandingToken,
                    BlacklistedToken,
                    Session,
                )
            ]
        ).encode()
    ).hexdigest()


@pytest.fixture
def seeded():
    owner = User.objects.create_user(
        "csrf-fixture",
        role="MANAGER",
        password=secrets.token_hex(24),
        last_login=timezone.now() - timedelta(days=1),
    )
    active = create_session(owner.pk)
    revoked = create_session(owner.pk)
    revoke_session(revoked.session.pk, RevocationReason.LOGOUT)
    session = SessionStore()
    session["review"] = True
    session.create()
    assert User.objects.filter(
        pk=owner.pk, is_active=True, last_login__isnull=False
    ).exists()
    assert AuthSession.objects.filter(user=owner, revoked_at__isnull=True).exists()
    assert AuthSession.objects.filter(user=owner, revoked_at__isnull=False).exists()
    assert OutstandingToken.objects.filter(user=owner).count() == 2
    assert BlacklistedToken.objects.filter(token__user=owner).exists()
    session_exists = Session.objects.filter(session_key=session.session_key).exists()
    assert session_exists, "Missing seeded Django session"
    return active


def test_snapshot_detects_update(seeded):
    before = snapshot()
    with transaction.atomic():
        User.objects.filter(pk=seeded.session.user_id).update(last_login=None)
        detected = snapshot() != before
        assert detected, "Snapshot missed an in-place change"
        transaction.set_rollback(True)
    restored = snapshot() == before
    assert restored, "Mutation control did not roll back"


@pytest.mark.parametrize(
    "authorization", ["absent", "malformed", "invalid", "expired", "valid"]
)
def test_bootstrap_contract_and_no_writes(authorization, caplog, seeded, monkeypatch):
    def unexpected_auth(*args, **kwargs):
        pytest.fail("JWT authentication invoked on public bootstrap")

    monkeypatch.setattr(JWTAuthentication, "authenticate", unexpected_auth)
    pair = seeded
    headers = {}
    if authorization == "malformed":
        headers["HTTP_AUTHORIZATION"] = "Bearer"
    elif authorization == "invalid":
        headers["HTTP_AUTHORIZATION"] = "Bearer invalid"
    elif authorization == "valid":
        headers["HTTP_AUTHORIZATION"] = "Bearer " + pair.access
    elif authorization == "expired":
        from apps.users.tokens import validate_token

        claims = validate_token(pair.access, "access")
        claims.update(
            iat=int((timezone.now() - timedelta(hours=2)).timestamp()),
            exp=int((timezone.now() - timedelta(hours=1)).timestamp()),
        )
        headers["HTTP_AUTHORIZATION"] = "Bearer " + signed(claims)
    before = snapshot()
    client = APIClient(enforce_csrf_checks=True)
    for _ in range(2):
        response = client.get(
            URL,
            HTTP_ACCEPT="application/json",
            HTTP_ORIGIN="http://localhost:5173",
            **headers,
        )
        assert response.status_code == 200
        body = response.json()
        shape_ok = isinstance(body, dict) and set(body) == {"csrf_token"}
        assert shape_ok, "Unexpected bootstrap fields"
        valid_mask = isinstance(body["csrf_token"], str) and bool(body["csrf_token"])
        assert valid_mask, "Expected a nonempty mask"
        assert response["Content-Type"].startswith("application/json")
        only_csrf = set(response.cookies) == {"csrftoken"}
        assert only_csrf, "Unexpected bootstrap cookies"
        masked = body["csrf_token"] != response.cookies["csrftoken"].value
        assert masked, "Expected a masked CSRF token"
        assert {"cookie", "origin"} <= {
            v.strip().lower() for v in response["Vary"].split(",")
        }
        assert {"max-age=0", "no-cache", "no-store", "must-revalidate", "private"} <= {
            v.strip().lower() for v in response["Cache-Control"].split(",")
        }
        assert parse_http_date(response["Expires"]) <= timezone.now().timestamp()
        unlogged = (
            body["csrf_token"] not in caplog.text
            and response.cookies["csrftoken"].value not in caplog.text
        )
        assert unlogged, "Unexpected CSRF data in logs"
    unchanged = snapshot() == before
    assert unchanged, "Authentication state changed"


@pytest.mark.parametrize("secure", [False, True])
def test_cookie_policy(secure):
    with override_settings(CSRF_COOKIE_SECURE=secure):
        response, _ = bootstrap(APIClient())
    cookie = response.cookies["csrftoken"]
    policy_ok = (
        cookie["httponly"]
        and bool(cookie["secure"]) is secure
        and cookie["samesite"] == "Lax"
        and cookie["path"] == "/"
        and not cookie["domain"]
        and str(cookie["max-age"]) == str(settings.CSRF_COOKIE_AGE) == "31449600"
    )
    assert policy_ok, "Unexpected CSRF cookie policy"
    assert settings.CSRF_USE_SESSIONS is False
    assert settings.CSRF_HEADER_NAME == "HTTP_X_CSRFTOKEN"


@pytest.mark.parametrize(
    "method", ["post", "put", "patch", "delete", "head", "options"]
)
def test_methods(method, seeded):
    client = APIClient(enforce_csrf_checks=True)
    before = snapshot()
    response = getattr(client, method)(URL)
    assert response.status_code == (200 if method in ("head", "options") else 405)
    if method == "head":
        empty = response.content == b""
        assert empty, "Expected empty HEAD body"
    if method not in ("head", "options"):
        no_token = "csrf_token" not in response.json()
        assert no_token, "Unexpected token on error"
    no_credentials = not {"refresh_token", "sessionid"} & set(response.cookies)
    assert no_credentials, "Unexpected authentication cookie"
    unchanged = snapshot() == before
    assert unchanged, "Authentication state changed"


@pytest.mark.parametrize("debug", [False, True])
def test_schema_and_production_settings(debug):
    with override_settings(DEBUG=debug, ROOT_URLCONF="config.urls"):
        schema = SchemaGenerator().get_schema(public=True)
        paths = schema["paths"]
        assert {p for p in paths if "/auth/" in p} == {URL}
        assert set(paths[URL]) == {"get"}
        assert all("__test__" not in path for path in paths)
        operation = paths[URL]["get"]
        assert not operation.get("security") or {} in operation["security"]
        for status, fields in [("200", {"csrf_token"}), ("406", {"code", "detail"})]:
            content = operation["responses"][status]["content"]
            body = content["application/json"]["schema"]
            if "$ref" in body:
                body = schema["components"]["schemas"][body["$ref"].split("/")[-1]]
            assert set(body["properties"]) == set(body["required"]) == fields
            for field in fields:
                assert body["properties"][field]["type"] == "string"
    # Base production settings stay secure even when tests explicitly use HTTP.
    import config.settings as production

    assert production.CSRF_COOKIE_SECURE and production.CSRF_COOKIE_HTTPONLY
    assert settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] == [
        "rest_framework.permissions.IsAuthenticated"
    ]
    assert settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] == [
        "rest_framework_simplejwt.authentication.JWTAuthentication"
    ]


@override_settings(ROOT_URLCONF="tests.e2e.urls")
@pytest.mark.parametrize("cookie_mode", ["missing", "malformed", "valid"])
def test_probe_pairing_and_reinitialization(cookie_mode, seeded):
    before = snapshot()
    client = APIClient(enforce_csrf_checks=True)
    if cookie_mode == "malformed":
        client.cookies["csrftoken"] = "invalid!"
    elif cookie_mode == "valid":
        bootstrap(client)
    incoming = client.cookies.get("csrftoken")
    initial = incoming.value if incoming else None
    _, first = bootstrap(client)
    secret = client.cookies["csrftoken"].value
    preserved = initial == secret
    assert preserved is (cookie_mode == "valid")
    _, second = bootstrap(client)
    reused = client.cookies["csrftoken"].value == secret
    assert reused, "Expected unchanged CSRF secret"
    different_masks = first != second
    assert different_masks, "Expected fresh masks"
    assert client.get(PROBE).status_code == 405
    for token in (first, second):
        check_probe(client, 200, token)
    check_probe(client, 403)
    check_probe(client, 403, "invalid!")
    check_probe(APIClient(enforce_csrf_checks=True), 403, first)
    check_probe(client, 403, first, HTTP_ORIGIN="https://untrusted.invalid")
    other = APIClient(enforce_csrf_checks=True)
    _, other_token = bootstrap(other)
    check_probe(other, 403, first)
    check_probe(other, 200, other_token)
    del client.cookies["csrftoken"]
    _, fresh = bootstrap(client)
    replaced = client.cookies["csrftoken"].value != secret
    assert replaced, "Expected replacement CSRF secret"
    check_probe(client, 403, first)
    check_probe(client, 200, fresh)
    unchanged = snapshot() == before
    assert unchanged, "Authentication state changed"


def check_probe(client, expected, token=None, **headers):
    if token is not None:
        headers["HTTP_X_CSRFTOKEN"] = token
    status = client.post(PROBE, **headers).status_code
    assert status == expected


@pytest.mark.parametrize(
    "origin,allowed",
    [("http://localhost:5173", True), ("https://untrusted.invalid", False)],
)
def test_cors_remains_restricted(origin, allowed):
    client = APIClient()
    response = client.get(URL, HTTP_ORIGIN=origin)
    assert response.status_code == 200
    preflight = client.options(
        URL, HTTP_ORIGIN=origin, HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET"
    )
    assert preflight.status_code == 200
    assert settings.CSRF_TRUSTED_ORIGINS == []
    for result in (response, preflight):
        assert result.get("Access-Control-Allow-Origin") == (
            origin if allowed else None
        )
        assert result.get("Access-Control-Allow-Credentials") == (
            "true" if allowed else None
        )


@pytest.mark.parametrize("language", ["zh-hans", "en", "fr"])
@pytest.mark.parametrize("method", ["post", "put", "patch", "delete", "get"])
def test_error_contract(method, language, seeded):
    negotiation = method == "get"
    accept = "application/xml" if negotiation else "application/json"
    code = "not_acceptable" if negotiation else "method_not_allowed"
    before = snapshot()
    client = APIClient(enforce_csrf_checks=True)
    with translation.override(language):
        error = NotAcceptable() if negotiation else MethodNotAllowed(method.upper())
        response = getattr(client, method)(
            URL, HTTP_ACCEPT=accept, HTTP_ORIGIN="http://localhost:5173"
        )
        assert response.status_code == (406 if negotiation else 405)
        assert response["Content-Type"] == "application/json"
        assert set(response["Allow"].split(", ")) == {"GET", "HEAD", "OPTIONS"}
        assert response["Access-Control-Allow-Origin"] == "http://localhost:5173"
        assert "no-store" in response["Cache-Control"]
        body = response.json()
        localized = (
            isinstance(body.get("detail"), str)
            and bool(body["detail"].strip())
            and body["detail"] == str(error.detail)
        )
        assert localized, "Expected native localized detail"
    no_cookies = not response.cookies
    assert no_cookies, "Unexpected cookie on error"
    unchanged = snapshot() == before
    assert unchanged, "Authentication state changed"
    correct_code = body.get("code") == code
    assert correct_code, "Missing or incorrect stable error code"
    exact = set(body) == {"code", "detail"}
    assert exact, "Unexpected error fields"
