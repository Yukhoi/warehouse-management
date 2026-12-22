import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

OLD = [("users", "0001_initial")]
NEW = [("users", "0002_user_invariants")]
pytestmark = pytest.mark.django_db(transaction=True)


def migrate(target):
    executor = MigrationExecutor(connection)
    executor.migrate(target)
    return executor.loader.project_state(target).apps.get_model("users", "User")


def test_phase1_upgrade_preserves_records():
    old_user = migrate(OLD)
    try:
        user = old_user.objects.create(
            username="OriginalCase",
            role="ADMIN",
            display_name="Original",
            preferred_language="fr",
            is_staff=True,
            is_superuser=True,
            password="!unusable",
        )
        before = old_user.objects.values().get(pk=user.pk)
        new_user = migrate(NEW)
        assert new_user.objects.values().get(pk=user.pk) == before
    finally:
        migrate(NEW)


@pytest.mark.parametrize("conflict", ["username", "role", "language", "privileges"])
def test_upgrade_rejects_conflicts_without_changing_records(conflict):
    old_user = migrate(OLD)
    try:
        values = {"username": "Existing", "role": "ADMIN"}
        if conflict == "role":
            values["role"] = "OTHER"
        elif conflict == "language":
            values["preferred_language"] = "de"
        elif conflict == "privileges":
            values["is_staff"] = True
        old_user.objects.create(**values)
        if conflict == "username":
            old_user.objects.create(username="EXISTING", role="MANAGER")
        before = list(old_user.objects.order_by("pk").values())
        with pytest.raises(RuntimeError, match="User invariant preflight failed"):
            migrate(NEW)
        assert list(old_user.objects.order_by("pk").values()) == before
    finally:
        # Only synthetic rows in pytest's isolated database are removed.
        old_user.objects.all().delete()
        migrate(NEW)
