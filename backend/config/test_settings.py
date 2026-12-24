"""Explicit isolated tests only; never select this module for deployment."""

import os
from functools import partial
from unittest.mock import patch

import config.jwt_config

with (
    patch.object(
        config.jwt_config,
        "load_jwt_config",
        partial(config.jwt_config.load_jwt_config, _test_only=True),
    ),
    patch.dict(
        os.environ,
        {
            "JWT_SIGNING_KEY": "isolated-test-only-0123456789-abcdefghijk",
            "JWT_ISSUER": "warehouse-management",
            "JWT_AUDIENCE": "warehouse-management-api",
        },
    ),
):
    from config.settings import *  # noqa: F403
    from config.settings import DATABASES

if (
    DATABASES["default"]["HOST"]
    not in ("postgres-test", "db", "localhost", "127.0.0.1")
    or DATABASES["default"]["NAME"] != "wms_test"
):  # noqa: F405
    raise RuntimeError("Test settings require the isolated PostgreSQL test database")

# Explicit isolated HTTP test mode; never imported for deployment.
CSRF_COOKIE_SECURE = False
