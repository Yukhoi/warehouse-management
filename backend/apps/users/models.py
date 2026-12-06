import uuid

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    MANAGER = "MANAGER", "Manager"
    DELIVERY_AGENT = "DELIVERY_AGENT", "Delivery Agent"


class Language(models.TextChoices):
    CHINESE = "zh", "Chinese"
    FRENCH = "fr", "French"
    ENGLISH = "en", "English"


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["role"] = Role.ADMIN

        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    display_name = models.CharField(max_length=150)

    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.DELIVERY_AGENT,
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
    )

    preferred_language = models.CharField(
        max_length=5,
        choices=Language.choices,
        default=Language.CHINESE,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CustomUserManager()

    REQUIRED_FIELDS = ["display_name"]

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.display_name or self.username
