"""UI scenarios run once per --browser, like the plain UI tests.

pytest-playwright parametrizes browsers only for tests that request a browser fixture
when they are collected. pytest-bdd resolves step fixtures (page, admin_page, ...) later,
while the scenario runs - so without this, `--browser firefox --browser webkit` would
run every scenario on the first browser only.
"""

import pytest


@pytest.fixture(autouse=True)
def _run_per_browser(browser_name: str) -> str:
    return browser_name
