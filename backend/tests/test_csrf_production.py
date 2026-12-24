"""Run the real production middleware in a fresh process with no DB access."""

import os
import secrets
import subprocess
import sys
from unittest.mock import patch

import django
import pytest
from django.conf import settings
from django.test import Client

URL = "/api/v1/auth/csrf/"


def verify_normal_settings():
    with patch(
        "psycopg.connect", side_effect=RuntimeError("Unexpected database access")
    ) as connect:
        django.setup()
        assert settings.SETTINGS_MODULE == "config.settings"
        assert "config.test_settings" not in sys.modules
        assert settings.DEBUG is (os.environ["DJANGO_DEBUG"] == "true")
        assert settings.ROOT_URLCONF == "config.urls"
        assert settings.CSRF_COOKIE_SECURE
        response = Client(enforce_csrf_checks=True).get(URL, HTTP_HOST="localhost")
        assert response.status_code == 200
        assert set(response.cookies) == {"csrftoken"}
        cookie = response.cookies["csrftoken"]
        assert cookie["secure"] and cookie["httponly"]
        assert cookie["samesite"] == "Lax" and cookie["path"] == "/"
        assert not cookie["domain"] and "domain=" not in cookie.OutputString().lower()
        assert int(cookie["max-age"]) == settings.CSRF_COOKIE_AGE == 31449600
        assert not connect.called


@pytest.mark.unit
@pytest.mark.parametrize("debug", ["false", "true"])
def test_production_cookie(debug):
    assert settings.SETTINGS_MODULE == "config.test_settings"
    assert not settings.CSRF_COOKIE_SECURE
    response = Client(enforce_csrf_checks=True).get(URL)
    assert response.status_code == 200
    http_only_mode = not response.cookies["csrftoken"]["secure"]
    assert http_only_mode, "Expected explicit HTTP test cookie"
    # Allowlist the isolated routes supported by the standalone, test and CI runners.
    db = settings.DATABASES["default"]
    assert db["HOST"] in {"db", "postgres-test", "localhost", "127.0.0.1"}
    assert db["NAME"] in {"test_wms_test", "wms_test"}
    env = {
        "PYTHONDONTWRITEBYTECODE": "1",
        "DJANGO_SETTINGS_MODULE": "config.settings",
        "DJANGO_SECRET_KEY": secrets.token_hex(32),
        "DJANGO_ALLOWED_HOSTS": "localhost",
        "DJANGO_DEBUG": debug,
        "JWT_SIGNING_KEY": secrets.token_hex(32),
        "JWT_ISSUER": "warehouse-management",
        "JWT_AUDIENCE": "warehouse-management-api",
        "POSTGRES_HOST": db["HOST"],
        "POSTGRES_PORT": str(db["PORT"]),
        "POSTGRES_DB": "wms_test",
        "POSTGRES_USER": db["USER"],
        "POSTGRES_PASSWORD": secrets.token_hex(24),
    }
    result = subprocess.run(
        [sys.executable, "-m", "tests.test_csrf_production"],
        env=env,
        capture_output=True,
        timeout=30,
    )
    verified = result.returncode == 0 and result.stdout.strip() == b"verified"
    assert verified, "Production CSRF cookie verification failed"


if __name__ == "__main__":
    verify_normal_settings()
    print("verified")
