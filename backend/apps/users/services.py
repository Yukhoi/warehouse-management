"""Internal initial issuance and revocation. No credentials or HTTP authentication."""

from dataclasses import dataclass, field
from datetime import timedelta
from math import floor
from uuid import uuid4

from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.users import tokens
from apps.users.models import AuthSession, RevocationReason, User
from apps.users.security_logging import log_after_commit
from apps.users.tokens import calculate_token_expiry, validate_token


class SessionError(ValueError):
    """Fail-closed foundation integrity or eligibility failure."""


@dataclass(frozen=True)
class InitialSession:
    session: AuthSession
    access: str = field(repr=False)
    refresh: str = field(repr=False)


def get_session(session_id):
    return AuthSession.objects.filter(pk=session_id).first()


def session_state(session, *, now=None):
    if session.revoked_at is not None:
        return "REVOKED"
    if (now or timezone.now()) >= min(session.expires_at, session.absolute_expires_at):
        return "EXPIRED"
    return "ACTIVE"


def is_session_valid(session, *, now=None, user_id=None):
    # Re-read current user/session state; never rely on a caller's cached object.
    current = get_session(session.pk)
    return bool(
        current
        and session_state(current, now=now) == "ACTIVE"
        and (user_id is None or str(current.user_id) == str(user_id))
        and User.objects.filter(pk=current.user_id, is_active=True).exists()
    )


def _issue_initial_pair(session, now):
    """Only called inside create_session after the User lock; not a rotation API."""
    calculate_token_expiry(now, session.expires_at, session.absolute_expires_at)
    # Compatibility delegate for existing internal callers/tests. Signing and
    # persistence have exactly one authoritative implementation in tokens.py.
    prepared = tokens._prepare_initial_tokens(session, now=now)
    tokens._persist_prepared_refresh(prepared)
    return prepared.access, prepared.refresh


@transaction.atomic
def create_session(user_id, *, now=None, request_id=None):
    user = User.objects.select_for_update().filter(pk=user_id).first()
    if user is None or not user.is_active:
        raise SessionError("User is not eligible")
    current = now or timezone.now().replace(microsecond=0)
    if current.tzinfo is None or current.utcoffset() is None:
        raise SessionError("Aware time required")
    session = AuthSession(
        id=uuid4(),
        user=user,
        current_refresh_jti=uuid4().hex,
        created_at=current,
        last_refreshed_at=current,
        expires_at=current + timedelta(days=7),
        absolute_expires_at=current + timedelta(days=30),
    )
    session.save(force_insert=True)
    access, refresh = _issue_initial_pair(session, current)
    log_after_commit(
        "session_created", user_id=user.pk, session_id=session.pk, request_id=request_id
    )
    return InitialSession(session, access, refresh)


def _revoke_locked(session, reason, now, request_id):
    if session_state(session, now=now) != "ACTIVE":
        return session
    record = (
        OutstandingToken.objects.select_for_update()
        .filter(jti=session.current_refresh_jti)
        .first()
    )
    if record is None or record.user_id != session.user_id:
        raise SessionError("Current refresh record is missing or inconsistent")
    # This is integrity verification of a server-selected, locked DB record,
    # not authentication of a presented credential. Check it at its trusted
    # issuance instant, then bind every identity/time field back to the session.
    # validate_token's current-time authentication behavior remains unchanged.
    if record.created_at != session.last_refreshed_at:
        raise SessionError("Current refresh issuance metadata is inconsistent")
    claims = validate_token(record.token, "refresh", now=record.created_at)
    if (
        claims["jti"] != session.current_refresh_jti
        or claims["sid"] != str(session.pk)
        or claims["user_id"] != str(session.user_id)
        or record.expires_at.timestamp() != claims["exp"]
        or claims["iat"] != floor(record.created_at.timestamp())
        or claims["exp"] != floor(session.expires_at.timestamp())
    ):
        raise SessionError("Current refresh record is inconsistent")
    BlacklistedToken.objects.get_or_create(token=record)
    session.revoked_at, session.revocation_reason = now, reason
    session.save(update_fields=["revoked_at", "revocation_reason"])
    log_after_commit(
        "session_revoked",
        user_id=session.user_id,
        session_id=session.pk,
        reason=reason,
        request_id=request_id,
    )
    return session


def _reason(reason):
    if reason not in RevocationReason.values:
        raise SessionError("Invalid revocation reason")


@transaction.atomic
def revoke_session(session_id, reason, *, now=None, request_id=None):
    _reason(reason)
    owner = (
        AuthSession.objects.filter(pk=session_id)
        .values_list("user_id", flat=True)
        .first()
    )
    if owner is None:
        raise SessionError("Session does not exist")
    User.objects.select_for_update().get(pk=owner)
    session = (
        AuthSession.objects.select_for_update()
        .filter(pk=session_id, user_id=owner)
        .first()
    )
    if session is None:
        raise SessionError("Session does not exist")
    return _revoke_locked(session, reason, now or timezone.now(), request_id)


@transaction.atomic
def revoke_user_sessions(user_id, reason, *, now=None, request_id=None):
    _reason(reason)
    if not User.objects.select_for_update().filter(pk=user_id).first():
        raise SessionError("User does not exist")
    sessions = list(
        AuthSession.objects.select_for_update().filter(user_id=user_id).order_by("id")
    )
    current = now or timezone.now()
    for session in sessions:
        _revoke_locked(session, reason, current, request_id)
    return sessions
