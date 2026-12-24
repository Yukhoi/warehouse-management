import pytest
from django.conf import settings
from django.test import override_settings
from django.urls import Resolver404, resolve

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("debug", [False, True])
def test_normal_url_schema_isolation(debug):
    from drf_spectacular.generators import SchemaGenerator

    with override_settings(DEBUG=debug, ROOT_URLCONF="config.urls"):
        for path in (
            "/__test__/foundation/",
            "/__test__/csrf-probe/",
            "/api/v1/auth/login/",
            "/api/v1/auth/refresh/",
            "/api/v1/auth/me/",
            "/api/v1/auth/logout/",
            "/api/v1/auth/change-password/",
            "/api/v1/token/refresh/",
            "/api/v1/token/",
            "/api/v1/token/verify/",
        ):
            with pytest.raises(Resolver404):
                resolve(path)
        schema = SchemaGenerator().get_schema(public=True)
        assert all("__test__" not in path for path in schema["paths"])
        assert {p for p in schema["paths"] if "/auth/" in p} == {"/api/v1/auth/csrf/"}
        assert resolve("/api/v1/auth/csrf/").url_name == "csrf"


def test_cookie_csrf_cors_configuration():
    assert settings.REFRESH_COOKIE == dict(
        name="refresh_token",
        httponly=True,
        secure=True,
        samesite="Lax",
        path="/api/v1/auth/",
    )
    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE
    assert not settings.CORS_ALLOW_ALL_ORIGINS
    assert "*" not in settings.CORS_ALLOWED_ORIGINS
