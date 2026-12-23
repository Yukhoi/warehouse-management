import uuid

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.db.models.functions import Lower


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    MANAGER = "MANAGER", "Manager"
    DELIVERY_AGENT = "DELIVERY_AGENT", "Delivery Agent"


class Language(models.TextChoices):
    CHINESE = "zh", "Chinese"
    FRENCH = "fr", "French"
    ENGLISH = "en", "English"


class CustomUserManager(UserManager):
    def _create_user_object(self, username, email, password, **extra_fields):
        # Field validation does not query the database or change password semantics.
        for name in ("role", "preferred_language"):
            field = self.model._meta.get_field(name)
            value = extra_fields.get(name, field.get_default())
            field.clean(value, None)
        return super()._create_user_object(username, email, password, **extra_fields)

    @staticmethod
    def _validate_ordinary_flags(extra_fields):
        if extra_fields.get("is_staff", False) or extra_fields.get(
            "is_superuser", False
        ):
            raise ValueError(
                "Ordinary users cannot receive Django elevated privileges."
            )

    def create_user(self, username, email=None, password=None, **extra_fields):
        self._validate_ordinary_flags(extra_fields)
        return super().create_user(username, email, password, **extra_fields)

    async def acreate_user(self, username, email=None, password=None, **extra_fields):
        self._validate_ordinary_flags(extra_fields)
        return await super().acreate_user(username, email, password, **extra_fields)

    @staticmethod
    def _superuser_fields(extra_fields):
        if extra_fields.get("role", Role.ADMIN) != Role.ADMIN:
            raise ValueError("Django superusers must have the ADMIN business role.")
        return {**extra_fields, "role": Role.ADMIN}

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        return super().create_superuser(
            username, email, password, **self._superuser_fields(extra_fields)
        )

    async def acreate_superuser(
        self, username, email=None, password=None, **extra_fields
    ):
        return await super().acreate_superuser(
            username, email, password, **self._superuser_fields(extra_fields)
        )

    def get_by_natural_key(self, username):
        # PostgreSQL lowers both operands using the same collation as the index.
        return self.alias(username_lower=Lower("username")).get(
            username_lower=Lower(models.Value(username))
        )

    async def aget_by_natural_key(self, username):
        return await self.alias(username_lower=Lower("username")).aget(
            username_lower=Lower(models.Value(username))
        )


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
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values), name="users_valid_role"
            ),
            models.CheckConstraint(
                condition=models.Q(preferred_language__in=Language.values),
                name="users_valid_language",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(is_staff=False, is_superuser=False)
                    | models.Q(role=Role.ADMIN, is_staff=True, is_superuser=True)
                ),
                name="users_valid_django_privileges",
            ),
            models.UniqueConstraint(
                Lower("username"), name="users_username_lower_unique"
            ),
        ]

    def __str__(self):
        return self.display_name or self.username


class RevocationReason(models.TextChoices):
    LOGOUT = "LOGOUT", "Logout"
    PASSWORD_CHANGED = "PASSWORD_CHANGED", "Password changed"
    USER_DEACTIVATED = "USER_DEACTIVATED", "User deactivated"
    REFRESH_REPLAY = "REFRESH_REPLAY", "Refresh replay"
    SECURITY_REVOCATION = "SECURITY_REVOCATION", "Security revocation"


class AuthSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="auth_sessions", db_index=False
    )
    current_refresh_jti = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField()
    last_refreshed_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    absolute_expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    revocation_reason = models.CharField(
        max_length=32, choices=RevocationReason.choices, null=True, blank=True
    )

    class Meta:
        db_table = "auth_sessions"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(current_refresh_jti=""),
                name="auth_session_jti_nonempty",
            ),
            models.CheckConstraint(
                condition=models.Q(created_at__lte=models.F("last_refreshed_at")),
                name="auth_session_created_order",
            ),
            models.CheckConstraint(
                condition=models.Q(last_refreshed_at__lte=models.F("expires_at")),
                name="auth_session_refresh_order",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at__lte=models.F("absolute_expires_at")),
                name="auth_session_expiry_order",
            ),
            models.CheckConstraint(
                condition=models.Q(created_at__lt=models.F("absolute_expires_at")),
                name="auth_session_absolute_order",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(revoked_at__isnull=True, revocation_reason__isnull=True)
                    | models.Q(
                        revoked_at__isnull=False,
                        revocation_reason__isnull=False,
                        revocation_reason__in=RevocationReason.values,
                    )
                ),
                name="auth_session_revocation_pair",
            ),
            models.CheckConstraint(
                condition=models.Q(revoked_at__isnull=True)
                | models.Q(revoked_at__gte=models.F("created_at")),
                name="auth_session_revoked_order",
            ),
        ]
        indexes = [
            models.Index(
                fields=["user"],
                condition=models.Q(revoked_at__isnull=True),
                name="auth_session_live_user",
            ),
            models.Index(
                fields=["expires_at"],
                condition=models.Q(revoked_at__isnull=True),
                name="auth_session_live_expiry",
            ),
            models.Index(
                fields=["revoked_at"],
                condition=models.Q(revoked_at__isnull=False),
                name="auth_session_revoked_time",
            ),
        ]
