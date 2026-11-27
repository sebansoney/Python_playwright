"""Step definitions for features/ui/user_management.feature
(mirrors tests/ui/test_user_management.py)."""

from typing import Any

from playwright.sync_api import Page, Response, expect
from pytest_bdd import given, parsers, scenarios, then, when

from framework.components.dialogs import NextDialog
from framework.data.backdoor import Backdoor
from framework.data.cleanup import CleanupRegistry
from framework.data.factories import UserData, build_user
from framework.pages import UserFormPage, UsersPage
from tests.bdd.steps.common_steps import table_rows

scenarios("ui/user_management.feature")


def _with_name(text: str, user: UserData) -> str:
    return text.replace("<the user's name>", user.full_name)


def _expect_user_row(page: Page, user: UserData, datatable: list[list[str]]) -> None:
    users = UsersPage(page).expect_loaded().search(user.email)
    row = users.row(user.email)
    expect(row).to_have_count(1)
    for cell in table_rows(datatable):
        expect(users.table.cell(row, cell["column"])).to_have_text(_with_name(cell["value"], user))


@given("I am on the users page", target_fixture="screen")
def open_users(browser_page: Page) -> UsersPage:
    return UsersPage(browser_page).open()


@when(
    parsers.parse('I add a new user with the role "{role}" and the phone "{phone}"'),
    target_fixture="new_user",
)
def add_user(
    screen: UsersPage, backdoor: Backdoor, cleanup: CleanupRegistry, role: str, phone: str
) -> UserData:
    user = build_user(role=role, phone=phone)
    cleanup.add(f"delete user {user.email}", backdoor.delete_user_by_email, user.email)
    screen.open_add_user().fill(user).save()
    return user


@when(parsers.parse('I edit that user: rename them, make them an "{role}" and deactivate them'))
def edit_user(screen: UsersPage, scenario_user: UserData, role: str) -> None:
    form = screen.search(scenario_user.email).open_edit(scenario_user.email)
    form.fill(
        UserData(
            full_name=f"{scenario_user.full_name} Edited",
            email=scenario_user.email,
            password="",  # empty password = keep the current one
            role=role,
        )
    )
    form.set_active(False).save()


@when("I delete that user and confirm the dialog", target_fixture="dialog")
def delete_user(screen: UsersPage, scenario_user: UserData) -> NextDialog:
    return screen.search(scenario_user.email).delete(scenario_user.email, confirm=True)


@when("I save an empty new-user form", target_fixture="screen")
def save_empty_form(screen: UsersPage) -> UserFormPage:
    form = screen.open_add_user()
    form.save()
    return form


@when("I open the users page directly", target_fixture="response")
def open_users_directly(browser_page: Page) -> Response | None:
    return browser_page.goto(UsersPage.PATH)


@then("searching for the new user shows:")
def new_user_row(browser_page: Page, new_user: UserData, datatable: list[list[str]]) -> None:
    _expect_user_row(browser_page, new_user, datatable)


@then("searching for that user shows:")
def scenario_user_row(
    browser_page: Page, scenario_user: UserData, datatable: list[list[str]]
) -> None:
    _expect_user_row(browser_page, scenario_user, datatable)


@then(parsers.parse('the stored user has the role "{role}" and is inactive'))
def stored_user(backdoor: Backdoor, scenario_user: UserData, role: str) -> None:
    stored: dict[str, Any] | None = backdoor.find_user(scenario_user.email)
    assert stored is not None
    assert (stored["role"], stored["is_active"]) == (role, False)


@then(parsers.parse('the dialog asked "{message}"'))
def dialog_message(dialog: NextDialog, scenario_user: UserData, message: str) -> None:
    assert dialog.message == _with_name(message, scenario_user)


@then("searching for that user finds nobody")
def user_gone(screen: UsersPage, scenario_user: UserData) -> None:
    screen.search(scenario_user.email)
    expect(screen.empty_state).to_be_visible()


@then(parsers.parse("the response status is {status:d}"))
def response_status(response: Response | None, status: int) -> None:
    assert response is not None
    assert response.status == status


@then(parsers.parse('the navigation bar has no "{name}" link'))
def no_nav_link(browser_page: Page, name: str) -> None:
    expect(UsersPage(browser_page).nav.link(name)).to_have_count(0)
