import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def inspect_schema():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT conname,convalidated FROM pg_constraint "
            "WHERE conrelid='auth_sessions'::regclass"
        )
        constraints = dict(cursor.fetchall())
        for name in (
            "jti_nonempty",
            "created_order",
            "refresh_order",
            "expiry_order",
            "absolute_order",
            "revocation_pair",
            "revoked_order",
        ):
            assert constraints["auth_session_" + name]
        cursor.execute(
            "SELECT indexname,indexdef FROM pg_indexes WHERE tablename='auth_sessions'"
        )
        indexes = dict(cursor.fetchall())
        for name in (
            "auth_session_live_user",
            "auth_session_live_expiry",
            "auth_session_revoked_time",
        ):
            assert "WHERE" in indexes[name]
        for name, column, predicate in (
            ("auth_session_live_user", "user_id", "IS NULL"),
            ("auth_session_live_expiry", "expires_at", "IS NULL"),
            ("auth_session_revoked_time", "revoked_at", "IS NOT NULL"),
        ):
            assert f"({column})" in indexes[name]
            assert predicate in indexes[name]
        cursor.execute(
            "SELECT bool_and(indisvalid AND indisready) FROM pg_index "
            "WHERE indrelid='auth_sessions'::regclass"
        )
        assert cursor.fetchone() == (True,)
        cursor.execute(
            "SELECT conname FROM pg_constraint WHERE conrelid='users'::regclass"
        )
        names = {r[0] for r in cursor.fetchall()}
        assert {
            "users_valid_role",
            "users_valid_language",
            "users_valid_django_privileges",
            "users_username_key",
        } <= names
        cursor.execute(
            "SELECT indisunique,indisvalid FROM pg_index "
            "WHERE indexrelid='users_username_lower_unique'::regclass"
        )
        assert cursor.fetchone() == (True, True)
        assert {
            "token_blacklist_outstandingtoken",
            "token_blacklist_blacklistedtoken",
        } <= set(connection.introspection.table_names())


def test_fresh_migration_schema():
    # pytest-django has just installed the complete graph into a fresh test DB.
    assert connection.settings_dict["NAME"].startswith("test_")
    assert connection.vendor == "postgresql"
    inspect_schema()


def test_upgrade_preserves_phase21_users():
    executor = MigrationExecutor(connection)
    leaves = executor.loader.graph.leaf_nodes()
    old = [("users", "0002_user_invariants")]
    executor.migrate(old)
    historical = executor.loader.project_state(old).apps.get_model("users", "User")
    try:
        for i, (role, staff, active) in enumerate(
            [
                ("ADMIN", True, True),
                ("ADMIN", False, True),
                ("MANAGER", False, False),
                ("DELIVERY_AGENT", False, True),
            ]
        ):
            historical.objects.create(
                username=f"SyntheticCase{i}",
                display_name="Synthetic",
                role=role,
                preferred_language=["zh", "fr", "en", "zh"][i],
                is_staff=staff,
                is_superuser=staff,
                is_active=active,
                password="!synthetic-unusable",
            )
        before = list(historical.objects.order_by("pk").values())
        executor = MigrationExecutor(connection)
        executor.migrate(leaves)
        current = executor.loader.project_state(leaves).apps.get_model("users", "User")
        assert list(current.objects.order_by("pk").values()) == before
        inspect_schema()
    finally:
        MigrationExecutor(connection).migrate(leaves)
