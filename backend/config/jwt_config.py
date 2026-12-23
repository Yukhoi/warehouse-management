"""Fail-closed signing configuration, separate from Django's signing secret."""

from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured


def load_jwt_config(env, django_secret, *, _test_only=False):
    key = env.get("JWT_SIGNING_KEY", "")
    issuer = env.get("JWT_ISSUER", "")
    audience = env.get("JWT_AUDIENCE", "")
    if (
        not all(isinstance(value, str) for value in (key, issuer, audience))
        or any(char.isspace() for char in key)
        or ("test-only" in key.lower() and not _test_only)
        or issuer != issuer.strip()
        or audience != audience.strip()
        or len(key.encode()) < 32
        or len(set(key)) < 12
        or key == django_secret
        or "change-me" in key.lower()
        or not issuer.strip()
        or not audience.strip()
    ):
        raise ImproperlyConfigured(
            "Independent JWT signing key, issuer and audience are required."
        )
    return {
        "ALGORITHM": "HS256",
        "SIGNING_KEY": key,
        "ISSUER": issuer,
        "AUDIENCE": audience,
        "LEEWAY": 0,
        "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
        "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
        "ROTATE_REFRESH_TOKENS": True,
        "BLACKLIST_AFTER_ROTATION": True,
        "UPDATE_LAST_LOGIN": False,
        "USER_ID_FIELD": "id",
        "USER_ID_CLAIM": "user_id",
        "AUTH_HEADER_TYPES": ("Bearer",),
        "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    }
