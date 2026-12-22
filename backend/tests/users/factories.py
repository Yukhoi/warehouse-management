import factory
from factory.django import DjangoModelFactory

from apps.users.models import Role, User


class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda number: f"test-user-{number}")
    display_name = factory.Sequence(lambda number: f"Test User {number}")
    role = Role.DELIVERY_AGENT
    password = factory.django.Password("Factory-Test-Password-123!")

    class Params:
        superuser = factory.Trait(role=Role.ADMIN, is_staff=True, is_superuser=True)
