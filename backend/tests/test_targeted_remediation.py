"""Deterministic integration regressions for REV-001 and REV-002."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db import connection
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import AccessToken

from apps.users import services, tokens
from apps.users.models import AuthSession, RevocationReason, User

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
START = datetime(2026, 1, 1, microsecond=500000, tzinfo=UTC)


def user(name="remediation"):
    return User.objects.create_user(name, role="MANAGER")


@pytest.mark.parametrize(
    "fraction,offset",
    [(500000, n) for n in (-1, 0, 1, 499999, 500000, 500001)]
    + [(0, n) for n in (-1, 0, 1)],
)
def test_revocation_and_authentication_boundaries(fraction, offset):
    owner = user()
    start = START.replace(microsecond=fraction)
    result = services.create_session(owner.pk, now=start)
    jwt_deadline = (start + timedelta(days=7)).replace(microsecond=0)
    clock = jwt_deadline + timedelta(microseconds=offset)
    live = clock < result.session.expires_at
    assert services.is_session_valid(result.session, now=clock) is live
    if clock >= jwt_deadline:
        with pytest.raises(tokens.InvalidToken):
            tokens.validate_token(result.refresh, "refresh", now=clock)
    else:
        assert tokens.validate_token(result.refresh, "refresh", now=clock)
    services.revoke_session(result.session.pk, RevocationReason.LOGOUT, now=clock)
    result.session.refresh_from_db()
    assert (result.session.revoked_at is not None) is live
    assert BlacklistedToken.objects.count() == int(live)
    if live:
        original = (result.session.revoked_at, result.session.revocation_reason)
        services.revoke_session(
            result.session.pk,
            RevocationReason.SECURITY_REVOCATION,
            now=clock + timedelta(microseconds=1),
        )
        result.session.refresh_from_db()
        assert (result.session.revoked_at, result.session.revocation_reason) == original


def test_all_revocation_fractional_interval_isolation():
    owner, other = user(), user("other")
    first = services.create_session(owner.pk, now=START)
    services.create_session(owner.pk, now=START + timedelta(days=1))
    unrelated = services.create_session(other.pk, now=START)
    clock = first.session.expires_at - timedelta(microseconds=1)
    services.revoke_user_sessions(owner.pk, RevocationReason.LOGOUT, now=clock)
    assert AuthSession.objects.filter(user=owner, revoked_at=clock).count() == 2
    assert BlacklistedToken.objects.count() == 2
    unrelated.session.refresh_from_db()
    assert unrelated.session.revoked_at is None


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "owner",
        "expiry",
        "created",
        "malformed",
        "signature",
        "sid",
        "jti",
        "claim_exp",
    ],
)
def test_revocation_integrity_failure_rolls_back_all(fault):
    owner, other = user(), user("other")
    results = sorted(
        [services.create_session(owner.pk, now=START) for _ in range(2)],
        key=lambda r: r.session.pk,
    )
    unrelated = services.create_session(other.pk, now=START)
    target = results[-1]
    record = OutstandingToken.objects.get(jti=target.session.current_refresh_jti)
    if fault == "missing":
        record.delete()
    else:
        if fault == "owner":
            record.user = other
        elif fault == "expiry":
            record.expires_at += timedelta(seconds=1)
        elif fault == "created":
            record.created_at += timedelta(microseconds=1)
        elif fault == "malformed":
            record.token = "not-a-credential"
        else:
            from tests.test_jwt_contract import signed

            claims = tokens.validate_token(target.refresh, "refresh", now=START)
            if fault == "sid":
                claims["sid"] = str(unrelated.session.pk)
            elif fault == "jti":
                claims["jti"] = unrelated.session.current_refresh_jti
            elif fault == "claim_exp":
                claims["exp"] += 1
            record.token = signed(
                claims,
                key="different-synthetic-signing-key-0123456789"
                if fault == "signature"
                else None,
            )
        record.save()
    clock = target.session.expires_at - timedelta(microseconds=1)
    with pytest.raises((services.SessionError, tokens.InvalidToken)):
        services.revoke_user_sessions(owner.pk, RevocationReason.LOGOUT, now=clock)
    assert not AuthSession.objects.filter(revoked_at__isnull=False).exists()
    assert not BlacklistedToken.objects.exists()


def test_fractional_blacklist_failure_is_atomic(monkeypatch):
    owner = user()
    results = [services.create_session(owner.pk, now=START) for _ in range(2)]
    calls = []
    original = BlacklistedToken.objects.get_or_create

    def fail_later(*args, **kwargs):
        calls.append(True)
        if len(calls) == 2:
            raise RuntimeError("Synthetic later blacklist failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(BlacklistedToken.objects, "get_or_create", fail_later)
    with pytest.raises(RuntimeError, match="Synthetic later"):
        services.revoke_user_sessions(
            owner.pk,
            RevocationReason.LOGOUT,
            now=results[0].session.expires_at - timedelta(microseconds=1),
        )
    assert len(calls) == 2
    assert not BlacklistedToken.objects.exists()
    assert not AuthSession.objects.filter(revoked_at__isnull=False).exists()


def test_create_uses_canonical_primitives():
    owner = user()
    with (
        patch.object(
            tokens, "_prepare_initial_tokens", wraps=tokens._prepare_initial_tokens
        ) as prepare,
        patch.object(
            tokens, "_persist_prepared_refresh", wraps=tokens._persist_prepared_refresh
        ) as persist,
    ):
        result = services.create_session(owner.pk, now=START)
        assert prepare.call_count == persist.call_count == 1
        assert connection.in_atomic_block
    refresh = tokens.validate_token(result.refresh, "refresh", now=START)
    access = tokens.validate_token(result.access, "access", now=START)
    record = OutstandingToken.objects.get(jti=refresh["jti"])
    assert access["jti"] != refresh["jti"] == result.session.current_refresh_jti
    assert access["sid"] == refresh["sid"] == str(result.session.pk)
    assert access["user_id"] == refresh["user_id"] == str(owner.pk)
    assert bool(record.token == result.refresh)
    assert (
        record.user_id == owner.pk and record.expires_at.timestamp() == refresh["exp"]
    )
    owner.refresh_from_db()
    assert owner.last_login is None


@pytest.mark.parametrize("fault", ["prepare", "sign", "persist", "metadata", "invalid"])
def test_creation_faults_use_canonical_path_and_rollback(fault, monkeypatch):
    owner = user()

    def failure(*args, **kwargs):
        raise RuntimeError("Synthetic canonical failure")

    if fault == "prepare":
        monkeypatch.setattr(tokens, "_prepare_initial_tokens", failure)
    elif fault == "sign":
        monkeypatch.setattr(AccessToken, "__str__", failure)
    elif fault == "persist":
        monkeypatch.setattr(tokens, "_persist_prepared_refresh", failure)
    else:
        original = tokens._prepare_initial_tokens

        def changed(*args, **kwargs):
            value = original(*args, **kwargs)
            return (
                replace(value, session_id=uuid4())
                if fault == "metadata"
                else replace(value, refresh="invalid")
            )

        monkeypatch.setattr(tokens, "_prepare_initial_tokens", changed)
    with pytest.raises((RuntimeError, tokens.InvalidToken)):
        services.create_session(owner.pk, now=START)
    assert not AuthSession.objects.exists() and not OutstandingToken.objects.exists()


@pytest.mark.parametrize("permanent", [False, True])
def test_real_creation_bounded_jti_collision(permanent, monkeypatch):
    owner = user()
    calls = []

    def collide(self):
        calls.append(True)
        self.payload["jti"] = (
            "collision" if permanent or len(calls) <= 2 else "distinct-access"
        )

    original = tokens._prepare_initial_tokens

    def prepare(session, *, now):
        session.current_refresh_jti = "collision"
        session.save(update_fields=["current_refresh_jti"])
        return original(session, now=now)

    monkeypatch.setattr(tokens, "_prepare_initial_tokens", prepare)
    monkeypatch.setattr(AccessToken, "set_jti", collide)
    if permanent:
        with pytest.raises(ValueError, match="Distinct"):
            services.create_session(owner.pk, now=START)
        assert (
            len(calls) == 2
            and not AuthSession.objects.exists()
            and not OutstandingToken.objects.exists()
        )
    else:
        # One initial collision and one replacement are the only allowed attempts.
        def once(self):
            calls.append(True)
            self.payload["jti"] = "collision" if len(calls) == 1 else "distinct-access"

        monkeypatch.setattr(AccessToken, "set_jti", once)
        result = services.create_session(owner.pk, now=START)
        assert len(calls) == 2
        assert (
            tokens.validate_token(result.access, "access", now=START)["jti"]
            != "collision"
        )
