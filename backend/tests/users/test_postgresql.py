import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from asgiref.sync import sync_to_async
from django.contrib.auth import aauthenticate
from django.core.exceptions import ValidationError
from django.db import (
    IntegrityError,
    close_old_connections,
    connection,
    connections,
    transaction,
)

from apps.users.models import Language, Role, User

pytestmark = pytest.mark.django_db(transaction=True)


def assert_username_conflict(error):
    assert error.__cause__.sqlstate == "23505"
    assert error.__cause__.diag.constraint_name == "users_username_lower_unique"


def competing_writes(write, values):
    assert connection.vendor == "postgresql"
    barrier = Barrier(2)

    def worker(value):
        close_old_connections()
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("SET LOCAL statement_timeout = '30s'")
                    cursor.execute("SET LOCAL lock_timeout = '20s'")
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]
                # Align independent attempts; PostgreSQL decides scheduling.
                barrier.wait(timeout=15)
                write(value)
            return "written", backend_pid
        except IntegrityError as error:
            assert_username_conflict(error)
            return "duplicate", backend_pid
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(worker, values))
    assert sorted(result[0] for result in results) == ["duplicate", "written"]
    assert len({result[1] for result in results}) == 2
    return [result[0] for result in results]


def test_concurrent_case_insensitive_insert():
    def insert(username):
        User.objects.bulk_create([User(username=username, role=Role.MANAGER)])

    competing_writes(insert, ["ConcurrentEnzo", "concurrentenzo"])
    assert User.objects.count() == 1
    assert User.objects.get_by_natural_key("CONCURRENTENZO")


def test_concurrent_case_insensitive_update():
    users = [
        User.objects.create_user(name, role=Role.MANAGER)
        for name in ("original_a", "original_b")
    ]
    targets = ["UpdatedEnzo", "updatedenzo"]

    def update(value):
        pk, username = value
        assert User.objects.filter(pk=pk).update(username=username) == 1

    results = competing_writes(
        update, [(user.pk, target) for user, target in zip(users, targets, strict=True)]
    )
    owner = User.objects.get_by_natural_key("UPDATEDENZO")
    assert User.objects.count() == 2
    for user, target, result in zip(users, targets, results, strict=True):
        original = user.username
        user.refresh_from_db()
        assert user.username == (target if result == "written" else original)
        assert (user.pk == owner.pk) == (result == "written")


@pytest.mark.parametrize(
    "stored,lookup", [("Énzo", "éNZO"), ("Σ", "σ"), ("中文", "中文")]
)
def test_postgresql_lower_lookup(stored, lookup):
    user = User.objects.create_user(stored, role=Role.MANAGER)
    assert User.objects.get_by_natural_key(lookup) == user
    assert user.username == stored
    with pytest.raises(IntegrityError):
        User.objects.bulk_create([User(username=lookup, role=Role.MANAGER)])


def test_django_nfkc_creation_is_preserved():
    user = User.objects.create_user("Ｅｎｚｏ", role=Role.MANAGER)
    assert user.username == "Enzo"
    assert User.objects.get_by_natural_key("ENZO") == user


def run_async(scenario):
    async def run_and_close():
        try:
            await scenario()
        finally:
            # Close on the same thread-sensitive executor used by the async ORM.
            await sync_to_async(connections.close_all)()

    asyncio.run(run_and_close())


@pytest.mark.parametrize("username", ["AsyncEnzo", "asyncenzo", "ASYNCENZO"])
def test_async_authentication_preserves_casing(username):
    async def scenario():
        user = await User.objects.acreate_user(
            "AsyncEnzo", password="Async-Test-Password!", role=Role.ADMIN
        )
        assert await User.objects.aget_by_natural_key(username) == user
        assert (
            await aauthenticate(username=username, password="Async-Test-Password!")
            == user
        )
        await user.arefresh_from_db()
        assert user.username == "AsyncEnzo"

    run_async(scenario)


@pytest.mark.parametrize(
    "case", ["wrong-password", "case-wrong-password", "missing", "inactive", "unusable"]
)
def test_async_authentication_rejection(case):
    async def scenario():
        user = await User.objects.acreate_user(
            "AsyncEnzo",
            password=None if case == "unusable" else "Async-Test-Password!",
            role=Role.MANAGER,
            is_active=case != "inactive",
        )
        if case == "unusable":
            assert not user.has_usable_password()
        username = (
            "missing"
            if case == "missing"
            else "ASYNCENZO"
            if case == "case-wrong-password"
            else user.username
        )
        password = "wrong" if "wrong-password" in case else "Async-Test-Password!"
        assert await aauthenticate(username=username, password=password) is None

    run_async(scenario)


@pytest.mark.parametrize("superuser", [False, True])
def test_async_password_hashing(superuser):
    async def scenario():
        method = (
            User.objects.acreate_superuser if superuser else User.objects.acreate_user
        )
        kwargs = {} if superuser else {"role": Role.MANAGER}
        user = await method("async-password", password="Async-Test-Password!", **kwargs)
        await user.arefresh_from_db()
        assert user.password != "Async-Test-Password!"
        assert await user.acheck_password("Async-Test-Password!")
        assert not await user.acheck_password("wrong")
        if superuser:
            assert user.role == Role.ADMIN and user.is_staff and user.is_superuser

    run_async(scenario)


@pytest.mark.parametrize("role", Role.values)
@pytest.mark.parametrize("language", [None, *Language.values])
def test_async_manager_valid_roles_languages(role, language):
    async def scenario():
        extra = {} if language is None else {"preferred_language": language}
        user = await User.objects.acreate_user(
            "async-valid", role=role, is_active=False, password=None, **extra
        )
        await user.arefresh_from_db()
        assert user.role == role
        assert user.preferred_language == (language or "zh")
        assert not user.is_staff and not user.is_superuser and not user.is_active
        assert not user.has_usable_password()

    run_async(scenario)


@pytest.mark.parametrize(
    "extra,field",
    [
        ({}, "role"),
        ({"role": ""}, "role"),
        ({"role": None}, "role"),
        ({"role": "OTHER"}, "role"),
        ({"role": Role.ADMIN, "preferred_language": ""}, "preferred_language"),
        ({"role": Role.ADMIN, "preferred_language": "de"}, "preferred_language"),
        ({"role": Role.ADMIN, "preferred_language": None}, "preferred_language"),
    ],
)
def test_async_manager_invalid_fields(extra, field):
    async def scenario():
        with pytest.raises(ValidationError) as error:
            await User.objects.acreate_user("async-invalid", **extra)
        expected = (
            "invalid_choice"
            if extra.get(field) in ("OTHER", "de")
            else "null"
            if extra.get(field, "") is None
            else "blank"
        )
        assert error.value.code == expected
        assert not await User.objects.aexists()

    run_async(scenario)


@pytest.mark.parametrize("username", [None, ""])
def test_async_manager_requires_username(username):
    async def scenario():
        with pytest.raises(ValueError, match="username must be set"):
            await User.objects.acreate_user(username, role=Role.ADMIN)
        assert not await User.objects.aexists()

    run_async(scenario)


@pytest.mark.parametrize(
    "flags",
    [
        {"is_staff": True},
        {"is_superuser": True},
        {"is_staff": True, "is_superuser": True},
    ],
)
def test_async_manager_rejects_elevation(flags):
    async def scenario():
        with pytest.raises(ValueError, match="Ordinary users cannot receive"):
            await User.objects.acreate_user("async-elevated", role=Role.ADMIN, **flags)
        assert not await User.objects.aexists()

    run_async(scenario)


@pytest.mark.parametrize(
    "extra,message",
    [
        ({"role": Role.MANAGER}, "ADMIN business role"),
        ({"role": Role.DELIVERY_AGENT}, "ADMIN business role"),
        ({"role": "OTHER"}, "ADMIN business role"),
        ({"is_staff": False}, "is_staff=True"),
        ({"is_superuser": False}, "is_superuser=True"),
    ],
)
def test_async_manager_rejects_invalid_superuser(extra, message):
    async def scenario():
        with pytest.raises(ValueError, match=message):
            await User.objects.acreate_superuser("async-root", **extra)
        assert not await User.objects.aexists()

    run_async(scenario)


@pytest.mark.parametrize(
    "stored,lookup", [("I", "ı"), ("İ", "i"), ("ß", "SS"), ("σ", "ς"), ("é", "e\u0301")]
)
def test_unicode_identity_boundary(stored, lookup):
    # Raw SQL supplies a collation-dependent oracle; persisted rows and lookup
    # must agree with it. Bulk writes intentionally bypass Django's NFKC.
    with connection.cursor() as cursor:
        cursor.execute("SELECT lower(%s) = lower(%s)", [stored, lookup])
        equivalent = cursor.fetchone()[0]
    first = User.objects.bulk_create([User(username=stored, role=Role.MANAGER)])[0]
    assert User.objects.get_by_natural_key(stored) == first
    if equivalent:
        assert User.objects.get_by_natural_key(lookup) == first
        with pytest.raises(IntegrityError) as error:
            User.objects.bulk_create([User(username=lookup, role=Role.MANAGER)])
        assert_username_conflict(error.value)
        assert User.objects.count() == 1
    else:
        with pytest.raises(User.DoesNotExist):
            User.objects.get_by_natural_key(lookup)
        second = User.objects.bulk_create([User(username=lookup, role=Role.MANAGER)])[0]
        assert User.objects.get_by_natural_key(lookup) == second
        assert User.objects.get_by_natural_key(stored) == first
        assert first.pk != second.pk
        assert User.objects.count() == 2
