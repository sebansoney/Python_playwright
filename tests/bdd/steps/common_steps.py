"""Steps shared by all UI features: who is logged in, messages and form errors.

Conventions (see docs/bdd_guide.md):
* Accounts are named by role ("admin", "user") - passwords never appear in feature files;
  they come from settings (.env), exactly as in the plain pytest tests.
* ``browser_page`` is the Playwright page the scenario works in; ``screen`` is the page
  object (or form) currently in focus. Steps hand them on with ``target_fixture``.
* Steps stay thin: they call page objects, factories and the backdoor - no locators here.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, then
from pytest_bdd.compat import inject_fixture

from framework.components.layout import FlashMessage
from framework.data.factories import UserData
from framework.pages import LoginPage, ProductsPage


def focus(request: pytest.FixtureRequest, page_object: Any) -> None:
    """Make ``page_object`` the ``screen`` for the following steps.

    For steps that already return something else via ``target_fixture`` (e.g. the product
    they created) but also move the browser to a new page or form. Uses the same
    mechanism as ``target_fixture``."""
    inject_fixture(request, "screen", page_object)


def table_rows(datatable: list[list[str]]) -> list[dict[str, str]]:
    """Gherkin data table (header row first) -> list of dicts."""
    header, *rows = datatable
    return [dict(zip(header, row, strict=True)) for row in rows]


# ------------------------------------------------------------------ who am I
@given("I am not logged in", target_fixture="browser_page")
def anonymous_browser(page: Page) -> Page:
    return page


@given("I am logged in as an admin", target_fixture="browser_page")
def admin_browser(admin_page: Page) -> Page:
    return admin_page


@given("I am logged in as a standard user", target_fixture="browser_page")
def user_browser(user_page: Page) -> Page:
    return user_page


@given("a user account created for this scenario", target_fixture="scenario_user")
def scenario_user(user_factory: Callable[..., tuple[UserData, dict[str, Any]]]) -> UserData:
    user, _ = user_factory()  # own user: never modify shared seed accounts
    return user


@given("I am logged in as that user", target_fixture="browser_page")
def scenario_user_browser(page_for: Callable[[str, str], Page], scenario_user: UserData) -> Page:
    return page_for(scenario_user.email, scenario_user.password)


@given("I am on the products page", target_fixture="screen")
def open_products(browser_page: Page) -> ProductsPage:
    return ProductsPage(browser_page).open()


# ------------------------------------------------------------------ outcomes
@then(parsers.parse('I see the message "{text}"'))
def flash_message(browser_page: Page, text: str) -> None:
    FlashMessage(browser_page).expect_text(text)


@then(parsers.re(r"I am (still )?on the login page"))
def on_login_page(browser_page: Page) -> None:
    LoginPage(browser_page).expect_loaded()


@then(parsers.parse('the "{field}" field shows the error "{message}"'))
def field_error(screen: Any, field: str, message: str) -> None:
    screen.form.expect_error(field, message)


@then("the form shows these errors:")
def form_errors(screen: Any, datatable: list[list[str]]) -> None:
    for row in table_rows(datatable):
        screen.form.expect_error(row["field"], row["message"])


@then(parsers.parse('the page heading is "{text}"'))
def page_heading(browser_page: Page, text: str) -> None:
    expect(browser_page.get_by_role("heading", level=1)).to_have_text(text)
