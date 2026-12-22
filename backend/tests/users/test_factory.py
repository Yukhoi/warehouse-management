import uuid

import pytest
from django.contrib import admin

from apps.users.models import Language, Role, User
from tests.users.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("role", Role.values)
@pytest.mark.parametrize("language", Language.values)
def test_factory_roles_languages_and_password(role, language):
    user = UserFactory(role=role, preferred_language=language)
    assert user.role == role and user.preferred_language == language
    assert isinstance(user.pk, uuid.UUID)
    assert not user.is_staff and not user.is_superuser
    assert user.check_password("Factory-Test-Password-123!")
    assert user.password != "Factory-Test-Password-123!"


def test_factory_unique_inactive_and_superuser():
    first = UserFactory()
    second = UserFactory(is_active=False)
    root = UserFactory(superuser=True)
    assert first.username != second.username
    assert first.is_active and not second.is_active
    assert root.role == Role.ADMIN and root.is_staff and root.is_superuser


def test_admin_has_no_user_write_paths():
    assert not admin.site.is_registered(User)
