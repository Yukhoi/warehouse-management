from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import AuthSession, RevocationReason, User

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def test_initial_pair_and_revocation():
    from apps.users.services import create_session, is_session_valid, revoke_session
    from apps.users.tokens import validate_token

    user = User.objects.create_user("foundation", role="ADMIN")
    result = create_session(user.pk)
    session = result.session
    refresh = validate_token(result.refresh, "refresh")
    access = validate_token(result.access, "access")
    record = OutstandingToken.objects.get(jti=refresh["jti"])
    assert record.token == result.refresh and record.user_id == user.pk
    assert record.expires_at.timestamp() == refresh["exp"]
    assert session.current_refresh_jti == refresh["jti"]
    assert access["jti"] != refresh["jti"]
    assert access["sid"] == refresh["sid"] == str(session.pk)
    assert access["user_id"] == refresh["user_id"] == str(user.pk)
    assert session.absolute_expires_at - session.created_at == timedelta(days=30)
    assert session.expires_at - session.created_at == timedelta(days=7)
    assert is_session_valid(session, user_id=user.pk)
    user.refresh_from_db()
    assert user.last_login is None
    other = create_session(user.pk)
    revoke_session(session.pk, RevocationReason.LOGOUT)
    session.refresh_from_db()
    before = (session.revoked_at, session.revocation_reason)
    assert not is_session_valid(session)
    assert is_session_valid(other.session)
    with pytest.raises(TokenError):
        RefreshToken(result.refresh)
    revoke_session(session.pk, RevocationReason.SECURITY_REVOCATION)
    session.refresh_from_db()
    assert (session.revoked_at, session.revocation_reason) == before
    assert BlacklistedToken.objects.count() == 1


def test_inactive_and_missing_user():
    from uuid import uuid4

    from apps.users.services import SessionError, create_session

    u = User.objects.create_user("inactive", role="MANAGER", is_active=False)
    for pk in (u.pk, uuid4()):
        with pytest.raises(SessionError):
            create_session(pk)
    assert not AuthSession.objects.exists() and not OutstandingToken.objects.exists()


def test_eligibility_boundaries():
    from uuid import uuid4

    from apps.users.services import create_session, get_session, is_session_valid

    user = User.objects.create_user("boundaries", role="MANAGER")
    session = create_session(user.pk).session
    assert get_session(uuid4()) is None
    assert is_session_valid(session, now=session.expires_at - timedelta(microseconds=1))
    assert not is_session_valid(session, now=session.expires_at)
    AuthSession.objects.filter(pk=session.pk).update(
        expires_at=session.absolute_expires_at
    )
    assert is_session_valid(
        session, now=session.absolute_expires_at - timedelta(microseconds=1)
    )
    assert not is_session_valid(session, now=session.absolute_expires_at)
    assert not is_session_valid(session, user_id=uuid4())
    User.objects.filter(pk=user.pk).update(is_active=False)
    assert not is_session_valid(session)


def test_all_revocation_and_terminal_history():
    from apps.users.services import (
        SessionError,
        create_session,
        revoke_session,
        revoke_user_sessions,
    )

    user = User.objects.create_user("all", role="ADMIN")
    another = User.objects.create_user("other", role="MANAGER")
    sessions = [create_session(user.pk).session for _ in range(2)]
    other = create_session(another.pk).session
    revoke_user_sessions(user.pk, RevocationReason.SECURITY_REVOCATION)
    assert AuthSession.objects.filter(user=user, revoked_at__isnull=False).count() == 2
    other.refresh_from_db()
    assert other.revoked_at is None
    with pytest.raises(SessionError, match="Invalid revocation"):
        revoke_session(sessions[0].pk, "UNKNOWN")
    expired = create_session(another.pk).session
    revoke_session(expired.pk, RevocationReason.LOGOUT, now=expired.expires_at)
    expired.refresh_from_db()
    assert expired.revoked_at is None


@pytest.mark.parametrize(
    "point",
    ["signing", "outstanding", "session", "blacklist", "missing", "inconsistent"],
)
def test_faults_rollback(point, monkeypatch):
    from apps.users import services

    user = User.objects.create_user("fault", role="ADMIN")

    def failure(*args, **kwargs):
        raise RuntimeError("Synthetic persistence failure")

    if point in ("signing", "outstanding", "session"):
        if point == "signing":
            monkeypatch.setattr(services, "_issue_initial_pair", failure)
        elif point == "session":
            monkeypatch.setattr(AuthSession, "save", failure)
        else:
            monkeypatch.setattr(OutstandingToken.objects, "create", failure)
        with pytest.raises(RuntimeError):
            services.create_session(user.pk)
        assert (
            not AuthSession.objects.exists() and not OutstandingToken.objects.exists()
        )
    else:
        sessions = sorted(
            [services.create_session(user.pk).session for _ in range(2)],
            key=lambda s: s.pk,
        )
        if point == "blacklist":
            monkeypatch.setattr(BlacklistedToken.objects, "get_or_create", failure)
        elif point == "missing":
            OutstandingToken.objects.filter(
                jti=sessions[-1].current_refresh_jti
            ).delete()
        else:
            OutstandingToken.objects.filter(
                jti=sessions[-1].current_refresh_jti
            ).update(user=None)
        with pytest.raises((RuntimeError, services.SessionError)):
            services.revoke_user_sessions(user.pk, RevocationReason.LOGOUT)
        assert not AuthSession.objects.filter(revoked_at__isnull=False).exists()
        assert not BlacklistedToken.objects.exists()


def test_admin_and_signed_precision():
    from django.contrib import admin

    from apps.users.services import create_session
    from apps.users.tokens import validate_token

    assert not admin.site.is_registered(OutstandingToken)
    assert not admin.site.is_registered(BlacklistedToken)
    user = User.objects.create_user("precision", role="ADMIN")
    result = create_session(user.pk, now=timezone.now())
    for credential, kind in ((result.access, "access"), (result.refresh, "refresh")):
        payload = validate_token(credential, kind)
        assert type(payload["iat"]) is type(payload["exp"]) is int
        assert payload["exp"] > timezone.now().timestamp()
        assert (
            payload["exp"]
            <= min(
                result.session.expires_at, result.session.absolute_expires_at
            ).timestamp()
        )
    assert not {"token", "access", "refresh", "password"} & {
        f.name for f in AuthSession._meta.fields
    }


def test_insufficient_precision_cannot_persist_credential():
    from apps.users.services import _issue_initial_pair, create_session

    user = User.objects.create_user("short-life", role="MANAGER")
    result = create_session(user.pk)
    now = timezone.now().replace(microsecond=500000)
    result.session.expires_at = now + timedelta(microseconds=100000)
    before = OutstandingToken.objects.count()
    with pytest.raises(ValueError, match="Insufficient"):
        _issue_initial_pair(result.session, now)
    assert OutstandingToken.objects.count() == before


@pytest.mark.django_db(transaction=True)
def test_session_foreign_key_enforced():
    from uuid import uuid4

    from django.db import IntegrityError, transaction

    from tests.test_auth_session import values

    user = User.objects.create_user("fk-synthetic", role="ADMIN")
    data = values(user)
    data.pop("user")
    data["user_id"] = uuid4()
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        AuthSession.objects.create(**data)
    assert error.value.__cause__.sqlstate == "23503"
    assert not AuthSession.objects.exists()
