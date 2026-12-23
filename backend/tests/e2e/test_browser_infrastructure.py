import json

import pytest
from django.db import connection

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


def test_real_browser_health_and_isolation(live_server, browser, driver_factory):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_database(), current_user, rolsuper, rolcreatedb "
            "FROM pg_roles WHERE rolname=current_user"
        )
        name, user, superuser, createdb = cursor.fetchone()
    assert name == "test_wms_test" and user == "e2e_runner"
    assert not superuser and createdb
    browser.get("http://backend-e2e:8081/__test__/foundation/")
    assert browser.capabilities["browserName"] == "chrome"
    browser_version = browser.capabilities["browserVersion"]
    driver_version = browser.capabilities["chrome"]["chromedriverVersion"].split()[0]
    assert browser_version.split(".")[0] == driver_version.split(".")[0]
    print("Verified Chrome/ChromeDriver:", browser_version, driver_version)
    assert browser.find_element(By.ID, "ready").text == "Foundation harness"
    assert browser.find_element(By.ID, "javascript").text == "ready"
    assert browser.execute_script("return 6 * 7") == 42
    browser.find_element(By.ID, "health").click()
    result = WebDriverWait(browser, 10).until(
        lambda d: d.find_element(By.ID, "result").text
    )
    assert json.loads(result) == {
        "status": 200,
        "data": {"status": "UP", "database": "UP"},
    }
    browser.add_cookie({"name": "foundation_synthetic", "value": "isolated"})
    with driver_factory() as second:
        second.get("http://backend-e2e:8081/__test__/foundation/")
        assert second.get_cookie("foundation_synthetic") is None
        assert browser.get_cookie("foundation_synthetic")["value"] == "isolated"


def test_driver_failure_safe_cleanup(live_server, driver_factory):
    from selenium.common.exceptions import InvalidSessionIdException

    with (
        pytest.raises(RuntimeError, match="Synthetic browser failure"),
        driver_factory() as driver,
    ):
        driver.get("http://backend-e2e:8081/__test__/foundation/")
        raise RuntimeError("Synthetic browser failure")
    with pytest.raises(InvalidSessionIdException):
        driver.get("http://backend-e2e:8081/__test__/foundation/")
