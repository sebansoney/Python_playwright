"""Step definitions for features/ui/login.feature.

Mirrors tests/ui/test_login.py with the same page objects and assertions.
"""

import re

from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, scenarios, then, when

from config.settings import Settings
from framework.pages import DashboardPage, LoginPage

scenarios("ui/login.feature")


@given("I am on the login page", target_fixture="screen")
def open_login(browser_page: Page) -> LoginPage:
    return LoginPage(browser_page).open()


@given("I am on the dashboard", target_fixture="screen")
def open_dashboard(browser_page: Page) -> DashboardPage:
    return DashboardPage(browser_page).open()


@when(parsers.parse('I open "{path}"'))
def open_path(browser_page: Page, path: str) -> None:
    browser_page.goto(path)


@when(parsers.parse('I log in with the "{role}" account'), target_fixture="screen")
def log_in(browser_page: Page, settings: Settings, role: str) -> LoginPage:
    login = LoginPage(browser_page)
    login.login(*settings.credentials.require(role))
    return login


@when(
    parsers.parse('I log in with the "{role}" account email and the password "{password}"'),
    target_fixture="screen",
)
def log_in_with_password(
    browser_page: Page, settings: Settings, role: str, password: str
) -> LoginPage:
    email, _ = settings.credentials.require(role)
    login = LoginPage(browser_page)
    login.login(email, password)
    return login


@when(
    parsers.parse('I log in as "{email}" with the "{role}" account password'),
    target_fixture="screen",
)
def log_in_as_email(browser_page: Page, settings: Settings, email: str, role: str) -> LoginPage:
    _, password = settings.credentials.require(role)
    login = LoginPage(browser_page)
    login.login(email, password)
    return login


@when("I submit the login form without entering anything", target_fixture="screen")
def submit_empty(screen: LoginPage) -> LoginPage:
    screen.form.submit("Log in")
    return screen


@when("I log out")
def log_out(screen: DashboardPage) -> None:
    screen.nav.logout()


@then(parsers.parse('I see the dashboard greeting "{text}"'))
def dashboard_greeting(browser_page: Page, text: str) -> None:
    expect(DashboardPage(browser_page).welcome).to_have_text(text)


@then(parsers.parse('the navigation bar shows "{full_name}" with the role "{role}"'))
def nav_shows_user(browser_page: Page, full_name: str, role: str) -> None:
    nav = DashboardPage(browser_page).nav
    nav.expect_logged_in_as(full_name)
    expect(nav.current_role).to_have_text(role)


@then(parsers.parse('I see the login error "{text}"'))
def login_error(browser_page: Page, text: str) -> None:
    expect(LoginPage(browser_page).error_alert).to_have_text(text)


@then("no login error is shown")
def no_login_error(browser_page: Page) -> None:
    expect(LoginPage(browser_page).error_alert).to_have_count(0)


@then(parsers.parse('the email field still holds the "{role}" account email'))
def email_kept(browser_page: Page, settings: Settings, role: str) -> None:
    email, _ = settings.credentials.require(role)
    LoginPage(browser_page).form.expect_value("Email", email)


@then("the password field is empty")
def password_cleared(browser_page: Page) -> None:
    LoginPage(browser_page).form.expect_value("Password", "")


@then("opening the dashboard sends me back to the login page")
def session_gone(browser_page: Page) -> None:
    browser_page.goto(DashboardPage.PATH)
    LoginPage(browser_page).expect_loaded()


@then(parsers.parse('the address is "{path}"'))
def address_is(browser_page: Page, path: str) -> None:
    expect(browser_page).to_have_url(re.compile(re.escape(path) + "$"))
