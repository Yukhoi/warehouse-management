"""Batch A contracts; no session-service orchestration."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.users.tokens import InvalidToken, calculate_token_expiry, validate_token
from config.jwt_config import load_jwt_config
from tests.test_jwt_contract import claims, signed

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "field,value",
    [
        ("JWT_SIGNING_KEY", "  synthetic-key-0123456789-abcdefghijk  "),
        ("JWT_SIGNING_KEY", "isolated-test-only-0123456789-abcdefghijk"),
        ("JWT_SIGNING_KEY", None),
        ("JWT_ISSUER", None),
        ("JWT_AUDIENCE", None),
        ("JWT_ISSUER", " warehouse-management"),
        ("JWT_AUDIENCE", "warehouse-management-api "),
    ],
)
def test_configuration_rejects_unsafe_inputs(field, value):
    env = dict(
        JWT_SIGNING_KEY="synthetic-key-0123456789-abcdefghijk",
        JWT_ISSUER="warehouse-management",
        JWT_AUDIENCE="warehouse-management-api",
    )
    env[field] = value
    with pytest.raises(ImproperlyConfigured):
        load_jwt_config(env, "different-django-secret")


def test_validation_rejects_naive_clock():
    payload = claims()
    with pytest.raises(InvalidToken):
        validate_token(signed(payload), "access", now=datetime.now())


@pytest.mark.parametrize("kind", ["access", "refresh"])
def test_zero_leeway_expiry_and_issued_at(kind):
    payload = claims()
    payload["token_type"] = kind
    boundary = datetime.fromtimestamp(payload["exp"], UTC)
    token = signed(payload)
    assert validate_token(token, kind, now=boundary - timedelta(microseconds=1))
    for clock in (
        boundary,
        boundary + timedelta(microseconds=1),
        datetime.fromtimestamp(payload["iat"], UTC) - timedelta(microseconds=1),
    ):
        with pytest.raises(InvalidToken):
            validate_token(token, kind, now=clock)


@pytest.mark.parametrize("cutoff", ["sliding", "absolute"])
def test_exact_cutoff_and_previous_numericdate(cutoff):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    boundary = now + timedelta(seconds=10)
    sliding, absolute = (
        (boundary, boundary + timedelta(days=1))
        if cutoff == "sliding"
        else (boundary + timedelta(days=1), boundary)
    )
    # An integer-second cutoff remains issuable immediately before it.
    access, refresh = calculate_token_expiry(
        boundary - timedelta(seconds=1), sliding, absolute
    )
    assert access <= int(boundary.timestamp())
    assert type(access) is type(refresh) is int
    assert calculate_token_expiry(
        boundary - timedelta(microseconds=1), sliding, absolute
    )
    for clock in (boundary, boundary + timedelta(microseconds=1)):
        with pytest.raises(ValueError):
            calculate_token_expiry(clock, sliding, absolute)


@pytest.mark.parametrize("field", ["now", "sliding", "absolute"])
def test_naive_expiry_inputs(field):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    values = dict(
        now=now, sliding=now + timedelta(days=7), absolute=now + timedelta(days=30)
    )
    values[field] = values[field].replace(tzinfo=None)
    with pytest.raises(ValueError, match="Aware"):
        calculate_token_expiry(values["now"], values["sliding"], values["absolute"])


def initial_material():
    now = datetime.now(UTC).replace(microsecond=123456)
    return SimpleNamespace(
        user_id=uuid4(),
        id=uuid4(),
        current_refresh_jti=uuid4().hex,
        created_at=now,
        last_refreshed_at=now,
        expires_at=now + timedelta(days=7),
        absolute_expires_at=now + timedelta(days=30),
    )


def test_preparation_is_pure_and_omits_sensitive_claims():
    from apps.users.tokens import _prepare_initial_tokens

    material = initial_material()
    prepared = _prepare_initial_tokens(material, now=material.created_at)
    access = validate_token(prepared.access, "access", now=material.created_at)
    refresh = validate_token(prepared.refresh, "refresh", now=material.created_at)
    required = {"user_id", "sid", "jti", "iat", "exp", "iss", "aud", "token_type"}
    assert set(access) == set(refresh) == required
    assert access["jti"] != refresh["jti"]
    assert refresh["jti"] == material.current_refresh_jti
    assert access["sid"] == refresh["sid"] == str(material.id)
    assert access["user_id"] == refresh["user_id"] == str(material.user_id)
    assert access["exp"] <= (material.created_at + timedelta(minutes=15)).timestamp()
    assert refresh["exp"] <= material.expires_at.timestamp()
    assert bool(prepared.access not in repr(prepared))
    assert bool(prepared.refresh not in repr(prepared))


@pytest.mark.django_db
@pytest.mark.integration
def test_final_refresh_persistence_primitive():
    from django.db import transaction
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    from apps.users.models import User
    from apps.users.tokens import _persist_prepared_refresh, _prepare_initial_tokens

    material = initial_material()
    user = User.objects.create_user("batch-a-synthetic", role="MANAGER")
    material.user_id = user.pk
    prepared = _prepare_initial_tokens(material, now=material.created_at)
    with transaction.atomic():
        record = _persist_prepared_refresh(prepared)
    verified = validate_token(record.token, "refresh", now=material.created_at)
    assert bool(record.token == prepared.refresh)
    assert record.user_id == user.pk
    assert record.jti == verified["jti"] == material.current_refresh_jti
    assert record.expires_at.timestamp() == verified["exp"]
    assert record.created_at == material.created_at
    assert OutstandingToken.objects.count() == 1
    user.refresh_from_db()
    assert user.last_login is None


@pytest.mark.django_db(transaction=True)
def test_persistence_requires_transaction_and_rolls_back():
    from django.db import transaction
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    from apps.users.models import User
    from apps.users.tokens import _persist_prepared_refresh, _prepare_initial_tokens

    material = initial_material()
    material.user_id = User.objects.create_user("batch-a-rollback", role="ADMIN").pk
    prepared = _prepare_initial_tokens(material, now=material.created_at)
    with pytest.raises(RuntimeError, match="transaction"):
        _persist_prepared_refresh(prepared)
    with pytest.raises(RuntimeError, match="Synthetic"):
        with transaction.atomic():
            _persist_prepared_refresh(prepared)
            raise RuntimeError("Synthetic rollback")
    assert not OutstandingToken.objects.exists()


def test_blacklist_migration_graph():
    from django.db.migrations.loader import MigrationLoader
    from rest_framework_simplejwt.settings import api_settings

    assert "rest_framework_simplejwt.token_blacklist" in settings.INSTALLED_APPS
    loader = MigrationLoader(None)
    leaves = loader.graph.leaf_nodes("token_blacklist")
    assert len(leaves) == 1
    plan = loader.graph.forwards_plan(leaves[0])
    assert ("token_blacklist", "0001_initial") in plan
    assert ("users", "0001_initial") in plan
    assert api_settings.CHECK_REVOKE_TOKEN is False


@pytest.mark.parametrize(
    "missing",
    ["JWT_SIGNING_KEY", "JWT_ISSUER", "JWT_AUDIENCE", "test-key", "django-key"],
)
def test_production_settings_fail_closed_without_test_fallback(missing):
    import os
    import secrets
    import subprocess
    import sys

    env = dict(os.environ)
    env.update(
        JWT_SIGNING_KEY=secrets.token_hex(32),
        JWT_ISSUER="warehouse-management",
        JWT_AUDIENCE="warehouse-management-api",
    )
    if missing == "test-key":
        env["JWT_SIGNING_KEY"] = "isolated-test-only-0123456789-abcdefghijk"
    elif missing == "django-key":
        env["JWT_SIGNING_KEY"] = env["DJANGO_SECRET_KEY"]
    else:
        env.pop(missing)
    script = (
        "import sys\nfrom django.core.exceptions import ImproperlyConfigured\n"
        "try:\n import config.settings\n"
        "except ImproperlyConfigured:\n sys.exit(0)\n"
        "sys.exit(1)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=15,
    )
    assert result.returncode == 0


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name,value",
    [
        ("user_id", True),
        ("sid", []),
        ("iat", None),
        ("exp", False),
        ("jti", " "),
        ("user_id", "AAAAAAAA-AAAA-4AAA-AAAA-AAAAAAAAAAAA"),
        ("iss", []),
        ("aud", ["warehouse-management-api"]),
        ("token_type", None),
    ],
)
def test_invalid_claims_have_no_database_side_effects(
    name, value, django_assert_num_queries
):
    payload = claims()
    payload[name] = value
    encoded = signed(payload)
    with django_assert_num_queries(0), pytest.raises(InvalidToken):
        validate_token(encoded, "access")


@pytest.mark.parametrize("encoded", [None, "", "not-a-token", "a.b.c"])
def test_malformed_credentials_fail_safely(encoded):
    with pytest.raises(InvalidToken, match="Invalid credential"):
        validate_token(encoded, "access")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "attribute", ["user_id", "session_id", "refresh_jti", "refresh_expires_at"]
)
def test_persistence_rejects_mismatched_metadata(attribute):
    from dataclasses import replace

    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    from apps.users.tokens import _persist_prepared_refresh, _prepare_initial_tokens

    material = initial_material()
    prepared = _prepare_initial_tokens(material, now=material.created_at)
    changed = (
        prepared.refresh_expires_at + timedelta(seconds=1)
        if attribute == "refresh_expires_at"
        else uuid4().hex
        if attribute == "refresh_jti"
        else uuid4()
    )
    with pytest.raises(InvalidToken):
        _persist_prepared_refresh(replace(prepared, **{attribute: changed}))
    assert not OutstandingToken.objects.exists()


@pytest.mark.django_db
def test_blacklist_normal_library_validation():
    from rest_framework_simplejwt.exceptions import TokenError
    from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
    from rest_framework_simplejwt.tokens import RefreshToken

    from apps.users.models import User
    from apps.users.tokens import _persist_prepared_refresh, _prepare_initial_tokens

    material = initial_material()
    material.user_id = User.objects.create_user("batch-a-blacklist", role="ADMIN").pk
    prepared = _prepare_initial_tokens(material, now=material.created_at)
    record = _persist_prepared_refresh(prepared)
    RefreshToken(prepared.refresh)
    BlacklistedToken.objects.create(token=record)
    with pytest.raises(TokenError, match="blacklisted"):
        RefreshToken(prepared.refresh)


@pytest.mark.parametrize(
    "field", ["created_at", "last_refreshed_at", "expires_at", "absolute_expires_at"]
)
def test_preparation_does_not_allow_arbitrary_rotation(field):
    from apps.users.tokens import _prepare_initial_tokens

    material = initial_material()
    now = material.created_at
    setattr(material, field, getattr(material, field) + timedelta(seconds=1))
    with pytest.raises(ValueError):
        _prepare_initial_tokens(material, now=now)
