"""Real browser CSRF bootstrap, transport, HttpOnly and protected pairing."""

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


def initialize(driver):
    driver.get("http://backend-e2e:8081/__test__/foundation/")
    driver.find_element(By.ID, "csrf-bootstrap").click()
    WebDriverWait(driver, 10).until(
        lambda d: d.find_element(By.ID, "csrf-status").text == "200"
    )
    cookie = driver.get_cookie("csrftoken")
    present = bool(cookie and cookie.get("value"))
    assert present, "Expected browser CSRF cookie"
    policy_ok = (
        cookie["httpOnly"]
        and cookie["sameSite"] == "Lax"
        and cookie["path"] == "/"
        and not cookie["secure"]
    )
    assert policy_ok, "Unexpected browser cookie policy"
    assert driver.execute_script(
        "return !document.cookie.split(';').some("
        "v => v.trim().startsWith('csrftoken='))"
    )
    assert driver.execute_script("return window.csrfReady()")
    masked = read_mask(driver) != cookie["value"]
    assert masked, "Expected masked browser token"
    return cookie


def read_mask(driver):
    return driver.execute_script("return window.csrfTokenForIsolationTest()")


def submit_mask(driver, mask):
    return driver.execute_async_script(
        "const done=arguments[1]; window.csrfProbeWithToken(arguments[0]).then(done);",
        mask,
    )


def probe(driver, mode):
    return driver.execute_async_script(
        "const done=arguments[arguments.length-1]; "
        "window.csrfProbe(arguments[0]).then(done);",
        mode,
    )


def test_browser_csrf_transport_and_pairing(live_server, browser):
    initialize(browser)
    browser.find_element(By.ID, "csrf-submit").click()
    WebDriverWait(browser, 10).until(
        lambda d: d.find_element(By.ID, "csrf-probe-status").text == "200"
    )
    assert probe(browser, "missing") == 403
    assert probe(browser, "wrong") == 403
    assert probe(browser, "repeat") == 200
    browser.delete_cookie("csrftoken")
    assert probe(browser, "current") == 403
    assert browser.execute_script(
        "return localStorage.length === 0 && sessionStorage.length === 0"
    )


def test_independent_browser_csrf_secrets(live_server, browser, driver_factory):
    first = initialize(browser)
    with driver_factory() as second:
        other = initialize(second)
        independent = first["value"] != other["value"]
        assert independent, "Expected independent browser secrets"
        distinct_sessions = browser.session_id != second.session_id
        assert distinct_sessions, "Expected independent WebDriver sessions"
        assert probe(browser, "current") == probe(second, "current") == 200
        for driver, peer, original in (
            (browser, second, first),
            (second, browser, other),
        ):
            earlier = read_mask(driver)
            status = submit_mask(driver, read_mask(peer))
            assert status == 403
            status = driver.execute_async_script(
                "const done=arguments[0]; bootstrapCSRF().then(done);"
            )
            assert status == 200
            current = driver.get_cookie("csrftoken")
            present = bool(current and current.get("value"))
            assert present, "Expected retained browser cookie"
            unchanged = current["value"] == original["value"]
            assert unchanged, "Expected stable browser secret"
            newer = read_mask(driver)
            remasked = (
                isinstance(newer, str)
                and bool(newer)
                and earlier != newer
                and newer != original["value"]
            )
            assert remasked, "Expected a new mask"
            for mask in (earlier, newer):
                status = submit_mask(driver, mask)
                assert status == 200
            assert probe(driver, "missing") == 403
            status = submit_mask(driver, read_mask(peer))
            assert status == 403
