import json
import time
from contextlib import contextmanager
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from django.conf import settings


@pytest.fixture
def driver_factory():
    if (
        settings.ROOT_URLCONF != "tests.e2e.urls"
        or settings.DATABASES["default"]["HOST"] != "db"
    ):
        pytest.fail(
            "Explicit E2E requires isolated E2E settings and Docker infrastructure"
        )
    from selenium import webdriver

    endpoint = "http://selenium:4444"
    deadline = time.monotonic() + 60
    while True:
        try:
            with urlopen(endpoint + "/status", timeout=3) as response:
                if json.load(response)["value"]["ready"]:
                    break
        except (URLError, TimeoutError, OSError):
            pass
        if time.monotonic() >= deadline:
            pytest.fail("Remote WebDriver did not become ready within 60 seconds")
        # Bounded readiness polling only; no test assertion retries.
        time.sleep(0.5)

    @contextmanager
    def open_driver():
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1440,900")
        driver = webdriver.Remote(command_executor=endpoint, options=options)
        try:
            driver.implicitly_wait(0)
            driver.set_page_load_timeout(30)
            driver.set_script_timeout(15)
            yield driver
        finally:
            driver.quit()

    return open_driver


@pytest.fixture
def browser(driver_factory):
    with driver_factory() as driver:
        yield driver
