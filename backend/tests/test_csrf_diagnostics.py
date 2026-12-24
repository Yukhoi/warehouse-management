"""Exercise the real CSRF comparison statements with inert operands only."""

import ast
import subprocess
import sys
from pathlib import Path
from textwrap import indent
from unittest.mock import Mock

import pytest

from tests.e2e.test_csrf import initialize

pytestmark = pytest.mark.unit
MARKERS = ("!INERT-LEFT!", "!INERT-RIGHT!")


def comparison_source(file, expression):
    """Select the comparison and its assertion without depending on line numbers."""
    tree = ast.parse((Path(__file__).parent / file).read_text())
    for block in ast.walk(tree):
        statements = getattr(block, "body", None)
        if not isinstance(statements, list):
            continue
        for index, stmt in enumerate(statements):
            if not isinstance(stmt, (ast.Assign, ast.Assert)):
                continue
            if not any(
                isinstance(node, ast.Compare) and ast.unparse(node) == expression
                for node in ast.walk(stmt)
            ):
                continue
            if isinstance(stmt, ast.Assert):
                return ast.unparse(stmt)
            check = statements[index + 1]
            assert isinstance(check, ast.Assert)
            assert ast.unparse(check.test) == ast.unparse(stmt.targets[0])
            return ast.unparse(stmt) + "\n" + ast.unparse(check)
    pytest.fail("Missing CSRF comparison control")


@pytest.mark.parametrize(
    "flags", [[], ["-v"], ["-v", "-s"]], ids=["normal", "ci", "grid"]
)
def test_failure_output(tmp_path, flags):
    cases = {
        "api_mask": (
            "test_csrf_api.py",
            "body['csrf_token'] != response.cookies['csrftoken'].value",
        ),
        "reuse": ("test_csrf_api.py", "client.cookies['csrftoken'].value == secret"),
        "renew": ("test_csrf_api.py", "client.cookies['csrftoken'].value != secret"),
        "browser_mask": ("e2e/test_csrf.py", "read_mask(driver) != cookie['value']"),
        "browser_reuse": ("e2e/test_csrf.py", "current['value'] == original['value']"),
        "browser": ("e2e/test_csrf.py", "first['value'] != other['value']"),
    }
    source = "import os\nfrom types import SimpleNamespace\n"
    for name, (file, expression) in cases.items():
        check = comparison_source(file, expression)
        for outcome in ("pass", "fail"):
            same = ("==" in expression) == (outcome == "pass")
            source += f"""
def test_{name}_{outcome}():
    left = os.environ["LEFT"]
    right = {"left" if same else 'os.environ["RIGHT"]'}
    body = {{"csrf_token": left}}
    morsel = SimpleNamespace(value=right)
    response = client = SimpleNamespace(cookies={{"csrftoken": morsel}})
    secret = left

    def read_mask(driver):
        return driver.mask

    driver = SimpleNamespace(mask=left)
    cookie = {{"value": right}}
    current, original = first, other = {{"value": left}}, {{"value": right}}
{indent(check, "    ")}
"""
    (tmp_path / "test_controls.py").write_text(source)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *flags],
        cwd=tmp_path,
        env={
            "LEFT": MARKERS[0],
            "RIGHT": MARKERS[1],
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        },
        capture_output=True,
        text=True,
        timeout=30,
    )
    report = result.stdout + result.stderr
    # Rewritten bare assertions and assertions with constant messages differ.
    failures = sum(
        line.startswith(("E       assert ", "E       AssertionError:"))
        for line in report.splitlines()
    )
    expected = (
        result.returncode == 1
        and f"{len(cases)} failed, {len(cases)} passed" in report
        and all(
            f"FAILED test_controls.py::test_{name}_fail" in report for name in cases
        )
        and failures >= len(cases)
    )
    assert expected, "Controlled comparisons did not produce the expected failures"
    sanitized = all(marker not in report for marker in MARKERS)
    assert sanitized, "Sensitive comparison data appeared in pytest output"


def test_cookie_never_passed_to_page():
    driver = Mock()
    driver.find_element.return_value.text = "200"
    driver.get_cookie.return_value = {
        "value": MARKERS[0],
        "httpOnly": True,
        "sameSite": "Lax",
        "path": "/",
        "secure": False,
    }

    def script_result(script, *args):
        if "csrfTokenForIsolationTest" in script and not args:
            return MARKERS[1]
        return True

    driver.execute_script.side_effect = script_result
    initialize(driver)
    safe = all(
        MARKERS[0] not in repr(call)
        for execute in (driver.execute_script, driver.execute_async_script)
        for call in execute.call_args_list
    )
    assert safe, "Raw cookie passed to page JavaScript"
