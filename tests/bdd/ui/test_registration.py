"""Step definitions for features/ui/registration.feature (mirrors tests/ui/test_registration.py)."""

from playwright.sync_api import Page
from pytest_bdd import given, parsers, scenarios, then, when

from framework.data.backdoor import Backdoor
from framework.data.cleanup import CleanupRegistry
from framework.data.factories import UserData, build_user
from framework.pages import LoginPage, RegisterPage

scenarios("ui/registration.feature")

# Form label in the feature file -> UserData attribute ("Confirm password" is not stored).
_FIELDS = {"Full name": "full_name", "Email": "email", "Password": "password"}


@given("I am on the registration page", target_fixture="screen")
def open_register(browser_page: Page) -> RegisterPage:
    return RegisterPage(browser_page).open()


@when("I register a new user", target_fixture="new_user")
def register_new_user(
    screen: RegisterPage, backdoor: Backdoor, cleanup: CleanupRegistry
) -> UserData:
    user = build_user()
    cleanup.add(f"delete user {user.email}", backdoor.delete_user_by_email, user.email)
    screen.register(user)
    return user


@when(parsers.parse('I register a new user whose "{field}" is "{value}"'))
def register_with_invalid_field(screen: RegisterPage, field: str, value: str) -> None:
    if field == "Confirm password":
        screen.register(build_user(), confirm_password=value)
    else:
        screen.register(build_user(**{_FIELDS[field]: value}))


@when("I register a new user with that user's email")
def register_duplicate(screen: RegisterPage, scenario_user: UserData) -> None:
    screen.register(build_user(email=scenario_user.email))


@when("I log in as the new user")
def log_in_new_user(browser_page: Page, new_user: UserData) -> None:
    LoginPage(browser_page).login_as(new_user.email, new_user.password)


@then("the navigation bar shows the new user's name")
def nav_shows_new_user(browser_page: Page, new_user: UserData) -> None:
    LoginPage(browser_page).nav.expect_logged_in_as(new_user.full_name)


@then("I am still on the registration page")
def still_on_register(screen: RegisterPage) -> None:
    screen.expect_loaded()
