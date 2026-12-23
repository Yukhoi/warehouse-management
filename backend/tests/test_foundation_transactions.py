from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection, connections, transaction
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from apps.users.models import AuthSession, RevocationReason, User
from apps.users.services import create_session, revoke_session, revoke_user_sessions

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.concurrency]


@pytest.mark.parametrize("scenario", ["same", "different", "all", "fault"])
def test_competing_revocations(scenario):
    user = User.objects.create_user("race", role="ADMIN")
    sessions = [create_session(user.pk).session for _ in range(2)]
    barrier = Barrier(2)

    def worker(index):
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("SET LOCAL statement_timeout='30s'")
                    cursor.execute("SET LOCAL lock_timeout='20s'")
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                barrier.wait(timeout=15)
                if scenario == "all" and index == 1:
                    revoke_user_sessions(user.pk, RevocationReason.SECURITY_REVOCATION)
                else:
                    target = 0 if scenario == "same" else index
                    revoke_session(sessions[target].pk, RevocationReason.LOGOUT)
                if scenario == "fault" and index == 1:
                    raise RuntimeError("Synthetic worker rollback")
            return pid, "committed"
        except RuntimeError as error:
            if str(error) != "Synthetic worker rollback":
                raise
            return pid, "rolled_back"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, [0, 1]))
    assert len({pid for pid, _ in results}) == 2
    expected = 1 if scenario in ("same", "fault") else 2
    assert AuthSession.objects.filter(revoked_at__isnull=False).count() == expected
    assert BlacklistedToken.objects.count() == expected
    if scenario == "fault":
        sessions[1].refresh_from_db()
        assert sessions[1].revoked_at is None
        assert sorted(state for _, state in results) == ["committed", "rolled_back"]
    sessions[0].refresh_from_db()
    original = (sessions[0].revoked_at, sessions[0].revocation_reason)
    revoke_session(sessions[0].pk, RevocationReason.SECURITY_REVOCATION)
    sessions[0].refresh_from_db()
    assert (sessions[0].revoked_at, sessions[0].revocation_reason) == original


def test_logging_commit_and_rollback(caplog):
    import logging

    from apps.users.security_logging import log_after_commit

    caplog.set_level(logging.INFO, logger="wms.security")
    user = User.objects.create_user("logs", role="ADMIN")
    with pytest.raises(RuntimeError), transaction.atomic():
        result = create_session(user.pk)
        with transaction.atomic():
            revoke_session(result.session.pk, RevocationReason.LOGOUT)
        assert not caplog.records
        raise RuntimeError("Synthetic outer rollback")
    assert not caplog.records and not AuthSession.objects.exists()
    result = create_session(user.pk)
    revoke_session(result.session.pk, RevocationReason.LOGOUT)
    assert [r.security_event["event"] for r in caplog.records] == [
        "session_created",
        "session_revoked",
    ]
    assert all(
        set(r.security_event)
        <= {"event", "timestamp", "user_id", "session_id", "reason", "request_id"}
        for r in caplog.records
    )
    secret = "synthetic-credential-never-log"
    with pytest.raises(ValueError):
        log_after_commit(secret, user_id=user.pk, session_id=result.session.pk)
    assert secret not in caplog.text


@pytest.mark.django_db(transaction=True)
def test_actual_credentials_not_logged(caplog):
    import logging

    caplog.set_level(logging.INFO, logger="wms.security")
    user = User.objects.create_user(
        "log-secret", role="ADMIN", password="Synthetic-Log-Only-Password"
    )
    result = create_session(user.pk)
    revoke_session(result.session.pk, RevocationReason.LOGOUT)
    values = (
        result.refresh,
        result.access,
        user.password,
        "Synthetic-Log-Only-Password",
    )
    output = caplog.text + str([r.security_event for r in caplog.records])
    leaked = any(value in output for value in values)
    assert leaked is False
    assert "refresh=" not in repr(result) and "access=" not in repr(result)
