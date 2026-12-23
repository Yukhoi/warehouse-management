"""Small allowlist for committed foundation events, never credential payloads."""

import logging
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.users.models import RevocationReason

logger = logging.getLogger("wms.security")


def log_after_commit(event, *, user_id, session_id, reason=None, request_id=None):
    if event not in ("session_created", "session_revoked"):
        raise ValueError("Unsupported foundation event")
    data = {
        "event": event,
        "timestamp": timezone.now().isoformat(),
        "user_id": str(UUID(str(user_id))),
        "session_id": str(UUID(str(session_id))),
    }
    if reason is not None:
        if reason not in RevocationReason.values:
            raise ValueError("Invalid reason")
        data["reason"] = str(reason)
    if request_id is not None:
        data["request_id"] = str(UUID(str(request_id)))
    transaction.on_commit(
        lambda: logger.info(
            "Authentication foundation event", extra={"security_event": data}
        )
    )
