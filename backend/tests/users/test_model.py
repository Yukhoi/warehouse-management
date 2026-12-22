import uuid
from io import StringIO

import pytest
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction

from apps.users.models import Language, Role, User

pytestmark = pytest.mark.django_db


def create(**kwargs):
    return User.objects.create_user(
        username=kwargs.pop("username", "Enzo"),
        password=kwargs.pop("password", "Model-Test-Password-123!"),
        **{"role": Role.ADMIN, **kwargs},
    )


def test_configuration_uuid_and_profile():
    assert settings.AUTH_USER_MODEL == "users.User"
    assert get_user_model() is User
    assert issubclass(User, AbstractUser)
    user = create(display_name="Display")
    other = create(username="Other", is_active=False)
    user.refresh_from_db()
    assert isinstance(user.pk, uuid.UUID)
    assert user.pk != other.pk
    assert user.display_name == "Display"
    assert user.email == user.phone == ""
    assert user.is_active and not other.is_active
    assert user.last_login is None
    assert user.created_at and user.updated_at
    previous = user.updated_at
    user.display_name = "Updated"
    user.save()
    user.refresh_from_db()
    assert user.updated_at > previous


@pytest.mark.parametrize("username", ["Enzo", "enzo", "ENZO"])
def test_database_username_uniqueness(username):
    create()
    with transaction.atomic(), pytest.raises(IntegrityError):
        User.objects.create(username=username, role=Role.MANAGER)


@pytest.mark.parametrize("username", ["Enzo", "enzo", "ENZO"])
def test_lookup_and_authentication_preserve_casing(username):
    user = create()
    assert User.objects.get_by_natural_key(username) == user
    assert authenticate(username=username, password="Model-Test-Password-123!") == user
    user.refresh_from_db()
    assert user.username == "Enzo"


def test_missing_lookup():
    with pytest.raises(User.DoesNotExist):
        User.objects.get_by_natural_key("missing")


@pytest.mark.parametrize("role", Role.values)
def test_explicit_ordinary_roles(role):
    user = create(role=role)
    assert user.role == role
    assert not user.is_staff and not user.is_superuser


@pytest.mark.parametrize("extra", [{}, {"role": ""}, {"role": None}, {"role": "OTHER"}])
def test_role_required(extra):
    with pytest.raises((ValueError, ValidationError)):
        User.objects.create_user("ordinary", **extra)


def test_role_has_no_model_default():
    assert not User._meta.get_field("role").has_default()


@pytest.mark.parametrize("username", ["", None])
def test_username_required(username):
    with pytest.raises(ValueError):
        User.objects.create_user(username, role=Role.ADMIN)


@pytest.mark.parametrize("role", Role.values)
@pytest.mark.parametrize(
    "flags",
    [
        {"is_staff": True},
        {"is_superuser": True},
        {"is_staff": True, "is_superuser": True},
    ],
)
def test_ordinary_creation_rejects_elevation(role, flags):
    with pytest.raises(ValueError):
        create(role=role, **flags)


def test_superuser_and_password_security():
    user = User.objects.create_superuser("root", password="secure-test-password")
    assert user.role == Role.ADMIN
    assert user.is_staff and user.is_superuser
    assert user.password != "secure-test-password"
    assert user.check_password("secure-test-password")
    assert not user.check_password("wrong")


@pytest.mark.parametrize(
    "extra",
    [
        {"role": Role.MANAGER},
        {"role": Role.DELIVERY_AGENT},
        {"role": ""},
        {"is_staff": False},
        {"is_superuser": False},
    ],
)
def test_invalid_superuser(extra):
    with pytest.raises(ValueError):
        User.objects.create_superuser("root", **extra)


def test_createsuperuser_command():
    call_command(
        "createsuperuser",
        username="root",
        display_name="Root",
        interactive=False,
        stdout=StringIO(),
    )
    user = User.objects.get(username="root")
    assert user.role == Role.ADMIN and user.is_staff and user.is_superuser
    assert "role" not in User.REQUIRED_FIELDS


def test_password_and_unusable_semantics():
    user = create()
    assert user.password != "Model-Test-Password-123!"
    assert user.check_password("Model-Test-Password-123!")
    assert not user.check_password("wrong")
    assert not create(username="unusable", password=None).has_usable_password()


@pytest.mark.parametrize("language", Language.values)
def test_languages(language):
    assert create(preferred_language=language).preferred_language == language


def test_default_language():
    assert create().preferred_language == "zh"


@pytest.mark.parametrize("language", ["", "de", None])
def test_invalid_language(language):
    with pytest.raises((ValueError, ValidationError)):
        create(preferred_language=language)


@pytest.mark.parametrize(
    "values",
    [
        {"role": ""},
        {"role": "OTHER"},
        {"preferred_language": ""},
        {"preferred_language": "de"},
        {"role": Role.ADMIN, "is_staff": True},
        {"role": Role.ADMIN, "is_superuser": True},
        *[
            {"role": role, "is_staff": staff, "is_superuser": superuser}
            for role in [Role.MANAGER, Role.DELIVERY_AGENT]
            for staff, superuser in [(True, False), (False, True), (True, True)]
        ],
    ],
)
def test_database_invariants_bypass_manager(values):
    user = create()
    with transaction.atomic(), pytest.raises(IntegrityError):
        User.objects.filter(pk=user.pk).update(**values)


@pytest.mark.parametrize(
    "values",
    [
        {"role": "OTHER"},
        {"preferred_language": "de"},
        {"role": Role.MANAGER, "is_staff": True},
        {"role": Role.ADMIN, "is_staff": True},
    ],
)
def test_model_validation(values):
    user = User(username="valid", display_name="Valid", role=Role.ADMIN)
    for key, value in values.items():
        setattr(user, key, value)
    with pytest.raises(ValidationError):
        user.full_clean(exclude=["password"])


@pytest.mark.parametrize(
    "scenario",
    ["wrong-password", "case-wrong-password", "missing", "inactive", "unusable"],
)
def test_authentication_rejection(scenario):
    user = create(
        is_active=scenario != "inactive",
        password=None if scenario == "unusable" else "Model-Test-Password-123!",
    )
    if scenario == "unusable":
        assert not user.has_usable_password()
    username = (
        "missing"
        if scenario == "missing"
        else "ENZO"
        if scenario == "case-wrong-password"
        else user.username
    )
    password = "wrong" if "wrong-password" in scenario else "Model-Test-Password-123!"
    assert authenticate(username=username, password=password) is None


@pytest.mark.parametrize("display_name", ["Valid Display", ""])
def test_display_name_validation(display_name):
    user = User(
        username="profile-validation", display_name=display_name, role=Role.ADMIN
    )
    user.set_unusable_password()
    if display_name:
        user.full_clean()
    else:
        with pytest.raises(ValidationError) as error:
            user.full_clean()
        assert set(error.value.error_dict) == {"display_name"}
        assert error.value.error_dict["display_name"][0].code == "blank"
