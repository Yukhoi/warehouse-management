"""Explicit HTTP-only browser tests on the independent E2E Docker network."""

from config.test_settings import *  # noqa: F403

ROOT_URLCONF = "tests.e2e.urls"
ALLOWED_HOSTS = ["backend-e2e", "localhost", "testserver"]
REFRESH_COOKIE = {**REFRESH_COOKIE, "secure": False}  # noqa: F405
