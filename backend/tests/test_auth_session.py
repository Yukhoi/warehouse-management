from datetime import timedelta
from uuid import uuid4

import pytest
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from apps.users.models import AuthSession, User

pytestmark = pytest.mark.django_db


def values(user):
    now = timezone.now()
    return dict(
        user=user,
        current_refresh_jti=uuid4().hex,
        created_at=now,
        last_refreshed_at=now,
        expires_at=now + timedelta(days=7),
        absolute_expires_at=now + timedelta(days=30),
    )


def test_session_persistence_and_protection():
    user = User.objects.create_user("synthetic", role="ADMIN")
    session = AuthSession.objects.create(**values(user))
    assert session.pk.version == 4
    assert session.user == user
    assert AuthSession.objects.create(**values(user)).pk != session.pk
    with pytest.raises(ProtectedError):
        user.delete()


@pytest.mark.parametrize(
    "case",
    [
        "empty",
        "duplicate",
        "created",
        "refreshed",
        "absolute",
        "strict",
        "reason_only",
        "revoked_only",
        "unknown",
        "early",
    ],
)
def test_database_constraints(case):
    user = User.objects.create_user("synthetic", role="MANAGER")
    data = values(user)
    if case == "empty":
        data["current_refresh_jti"] = ""
    if case == "duplicate":
        AuthSession.objects.create(**data)
    if case == "created":
        data["last_refreshed_at"] -= timedelta(seconds=1)
    if case == "refreshed":
        data["expires_at"] = data["created_at"] - timedelta(seconds=1)
    if case == "absolute":
        data["expires_at"] = data["absolute_expires_at"] + timedelta(seconds=1)
    if case == "strict":
        for field in ("last_refreshed_at", "expires_at", "absolute_expires_at"):
            data[field] = data["created_at"]
    if case == "reason_only":
        data["revocation_reason"] = "LOGOUT"
    if case in ("revoked_only", "unknown", "early"):
        data["revoked_at"] = data["created_at"]
    if case == "unknown":
        data["revocation_reason"] = "UNKNOWN"
    if case == "early":
        data["revoked_at"] -= timedelta(seconds=1)
        data["revocation_reason"] = "LOGOUT"
    with pytest.raises(IntegrityError), transaction.atomic():
        AuthSession.objects.create(**data)
