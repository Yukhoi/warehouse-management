"""Internal deterministic expiry calculations; no HTTP authentication integration."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from math import floor
from uuid import UUID


def calculate_token_expiry(
    now: datetime, expires_at: datetime, absolute_expires_at: datetime
) -> tuple[int, int]:
    """Return bounded access/refresh NumericDates for an already-live session.

    Callers must establish user/session eligibility separately. Refresh expiry
    describes a future issuance bound; this helper does not rotate credentials.
    """
    for value in (now, expires_at, absolute_expires_at):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Aware timestamps are required")
    if now >= min(expires_at, absolute_expires_at):
        raise ValueError("Session has expired")
    access = floor(
        min(now + timedelta(minutes=15), expires_at, absolute_expires_at).timestamp()
    )
    refresh = floor(min(now + timedelta(days=7), absolute_expires_at).timestamp())
    if min(access, refresh) <= now.timestamp():
        raise ValueError("Insufficient remaining lifetime")
    return access, refresh


class InvalidToken(ValueError):
    """Credential rejected without leaking its contents."""


def validate_token(encoded, expected_type, *, now=None):
    """Validate signed claims only; this does not authenticate a live session."""
    import uuid

    import jwt
    from django.conf import settings
    from django.utils import timezone

    config = settings.SIMPLE_JWT
    required = ["user_id", "sid", "jti", "iat", "exp", "iss", "aud", "token_type"]
    try:
        claims = jwt.decode(
            encoded,
            config["SIGNING_KEY"],
            algorithms=["HS256"],
            issuer=config["ISSUER"],
            audience=config["AUDIENCE"],
            leeway=0,
            options={"require": required, "verify_exp": False, "verify_iat": False},
        )
        if (
            set(claims) != set(required)
            or claims["token_type"] != expected_type
            or expected_type not in ("access", "refresh")
        ):
            raise ValueError
        for name in ("user_id", "sid"):
            if (
                not isinstance(claims[name], str)
                or str(uuid.UUID(claims[name])) != claims[name]
            ):
                raise ValueError
        if not isinstance(claims["jti"], str) or not claims["jti"].strip():
            raise ValueError
        for name in ("iat", "exp"):
            if type(claims[name]) is not int:
                raise ValueError
        clock = timezone.now() if now is None else now
        if clock.tzinfo is None or clock.utcoffset() is None:
            raise ValueError
        current = clock.timestamp()
        if (
            not claims["iat"] <= current < claims["exp"]
            or claims["exp"] <= claims["iat"]
        ):
            raise ValueError
        if type(claims["iss"]) is not str or type(claims["aud"]) is not str:
            raise ValueError
        return claims
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError):
        raise InvalidToken("Invalid credential") from None


@dataclass(frozen=True)
class _PreparedInitialTokens:
    """Provisional initial credentials; never log or return before outer commit."""

    user_id: UUID
    session_id: UUID
    refresh_jti: str
    created_at: datetime
    refresh_expires_at: datetime
    access: str = field(repr=False)
    refresh: str = field(repr=False)


def _prepare_initial_tokens(session, *, now):
    """Pure initial-issuance primitive for a future locked creation flow.

    Does not authenticate, create sessions, rotate or persist anything. Batch B
    must establish current user eligibility and hold the appropriate locks.
    """
    from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

    if session.created_at != now or session.last_refreshed_at != now:
        raise ValueError("Initial timestamps must match issuance")
    if session.absolute_expires_at != now + timedelta(
        days=30
    ) or session.expires_at != now + timedelta(days=7):
        raise ValueError("Initial deadlines must match configured lifetimes")
    if (
        not isinstance(session.current_refresh_jti, str)
        or not session.current_refresh_jti.strip()
    ):
        raise ValueError("Refresh JTI is required")
    access_exp, refresh_exp = calculate_token_expiry(
        now, session.expires_at, session.absolute_expires_at
    )
    refresh, access = RefreshToken(), AccessToken()
    refresh["jti"] = session.current_refresh_jti
    if access["jti"] == refresh["jti"]:
        access.set_jti()
    if access["jti"] == refresh["jti"]:
        raise ValueError("Distinct token identifiers are required")
    for token, expiry in ((access, access_exp), (refresh, refresh_exp)):
        token["user_id"] = str(session.user_id)
        token["sid"] = str(session.id)
        token["iat"] = floor(now.timestamp())
        token["exp"] = expiry
    encoded_access, encoded_refresh = str(access), str(refresh)
    # Verify final material before it can reach persistence; never for_user(),
    # which persists an earlier representation before custom claims are set.
    validate_token(encoded_access, "access", now=now)
    validate_token(encoded_refresh, "refresh", now=now)
    return _PreparedInitialTokens(
        UUID(str(session.user_id)),
        UUID(str(session.id)),
        session.current_refresh_jti,
        now,
        datetime.fromtimestamp(refresh_exp, UTC),
        encoded_access,
        encoded_refresh,
    )


def _persist_prepared_refresh(prepared):
    """Persist final verified refresh within the caller's atomic transaction.

    No session creation/locking occurs here. The caller must lock the user and
    establish ownership in Batch B; this is not a standalone issuance service.
    """
    from django.db import connection
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    if not connection.in_atomic_block:
        raise RuntimeError("An explicit transaction is required")
    claims = validate_token(prepared.refresh, "refresh", now=prepared.created_at)
    if (
        claims["user_id"] != str(prepared.user_id)
        or claims["sid"] != str(prepared.session_id)
        or claims["jti"] != prepared.refresh_jti
        or claims["iat"] != floor(prepared.created_at.timestamp())
        or claims["exp"] != prepared.refresh_expires_at.timestamp()
    ):
        raise InvalidToken("Inconsistent prepared credential")
    return OutstandingToken.objects.create(
        user_id=prepared.user_id,
        jti=claims["jti"],
        token=prepared.refresh,
        created_at=prepared.created_at,
        expires_at=prepared.refresh_expires_at,
    )
