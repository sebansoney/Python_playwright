"""Step definitions for features/ui/browser_capabilities.feature
(mirrors tests/ui/test_ui_capabilities.py)."""

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from playwright.sync_api import Download, Page, expect
from pytest_bdd import given, parsers, scenarios, then, when

from framework.core.paths import TEST_DATA_DIR
from framework.data.backdoor import Backdoor
from framework.data.cleanup import CleanupRegistry
from framework.data.factories import ProductData, build_product
from framework.pages import ProductDetailPage, ProductsPage, ProfilePage, ToolsPage
from framework.utilities.files import read_csv, write_csv
from tests.bdd.steps.common_steps import table_rows

scenarios("ui/browser_capabilities.feature")

CSV_COLUMNS = ("name", "sku", "category", "price", "stock", "description")


def _names(text: str) -> list[str]:
    return [part.strip() for part in text.split(",")]


# ------------------------------------------------------------------ pages
@given("I am on the tools page", target_fixture="screen")
def open_tools(browser_page: Page) -> ToolsPage:
    return ToolsPage(browser_page).open()


@given("I am on my profile page", target_fixture="screen")
def open_profile(browser_page: Page) -> ProfilePage:
    return ProfilePage(browser_page).open()


# --------------------------------------------------------------- download
@when("I export the products", target_fixture="csv_download")
def export_products(screen: ToolsPage, tmp_path: Path) -> tuple[Download, Path]:
    download = screen.export_products()
    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    return download, saved


@then('the downloaded file is named like "products_<yyyymmdd>.csv"')
def download_name(csv_download: tuple[Download, Path]) -> None:
    assert re.fullmatch(r"products_\d{8}\.csv", csv_download[0].suggested_filename)


@then(parsers.parse('the CSV has the columns "{columns}"'))
def csv_columns(csv_download: tuple[Download, Path], columns: str) -> None:
    header, _ = read_csv(csv_download[1])
    assert header == _names(columns)


@then(parsers.parse('the CSV contains the products "{skus}"'))
def csv_skus(csv_download: tuple[Download, Path], skus: str) -> None:
    _, rows = read_csv(csv_download[1])
    assert set(_names(skus)) <= {row["sku"] for row in rows}


@then(parsers.parse('the CSV row for "{sku}" has the name "{name}" and the price "{price}"'))
def csv_row(csv_download: tuple[Download, Path], sku: str, name: str, price: str) -> None:
    _, rows = read_csv(csv_download[1])
    row = next(row for row in rows if row["sku"] == sku)
    assert (row["name"], row["price"]) == (name, price)


# ----------------------------------------------------------------- import
@given(
    parsers.parse(
        "a CSV file with one valid product and one product priced at {price:g} "
        'in category "{category}"'
    ),
    target_fixture="import_file",
)
def import_csv(
    tmp_path: Path, backdoor: Backdoor, cleanup: CleanupRegistry, price: float, category: str
) -> tuple[Path, ProductData, ProductData]:
    good = build_product()
    bad = build_product(category=category, price=price)
    for product in (good, bad):
        cleanup.add(f"delete product {product.sku}", backdoor.delete_product_by_sku, product.sku)
    csv_file = write_csv(tmp_path / "import.csv", CSV_COLUMNS, [good.to_api(), bad.to_api()])
    return csv_file, good, bad


@when("I import that CSV file")
def import_that_file(screen: ToolsPage, import_file: tuple[Path, ProductData, ProductData]) -> None:
    screen.import_products(import_file[0])


@when(parsers.parse('I import the test file "{name}"'))
def import_test_file(screen: ToolsPage, name: str) -> None:
    screen.import_products(TEST_DATA_DIR / name)


@then(parsers.parse('the import summary is "{text}"'))
def import_summary(screen: ToolsPage, text: str) -> None:
    expect(screen.import_summary).to_have_text(text)


@then(parsers.parse('the rejected rows list CSV line {line:d} with "{message}"'))
def import_rejected(screen: ToolsPage, line: int, message: str) -> None:
    expect(screen.import_errors_table.get_by_role("row").nth(1)).to_contain_text(str(line))
    expect(screen.import_errors_table).to_contain_text(message)


@then("only the valid product was stored")
def only_valid_stored(
    backdoor: Backdoor, import_file: tuple[Path, ProductData, ProductData]
) -> None:
    _, good, bad = import_file
    assert backdoor.find_product(good.sku) is not None
    assert backdoor.find_product(bad.sku) is None


@then(parsers.parse('the import error is "{text}"'))
def import_error(screen: ToolsPage, text: str) -> None:
    expect(screen.import_error).to_have_text(text)


# ----------------------------------------------------------------- avatar
@given("no profile picture is shown")
def no_avatar(screen: ProfilePage) -> None:
    expect(screen.avatar_image).to_have_count(0)


@when(parsers.parse('I upload the profile picture "{name}"'))
def upload_avatar(screen: ProfilePage, name: str) -> None:
    screen.upload_avatar(TEST_DATA_DIR / name)


@then("the profile picture is shown and really loaded")
def avatar_loaded(screen: ProfilePage) -> None:
    expect(screen.avatar_image).to_be_visible()
    # The <img> really loaded (naturalWidth > 0), not just rendered as broken.
    assert screen.avatar_image.evaluate("img => img.naturalWidth") == 16


@then(parsers.parse('the avatar error is "{text}"'))
def avatar_error(screen: ProfilePage, text: str) -> None:
    expect(screen.avatar_error).to_have_text(text)


# ------------------------------------------------- iframe, popup, new tab
@when(parsers.parse('I send "{message}" through the help contact form'))
def send_help_message(screen: ToolsPage, message: str) -> None:
    expect(screen.help_frame.get_by_role("heading", name="Help center")).to_be_visible()
    screen.help_message_box().fill(message)
    screen.help_frame.get_by_role("button", name="Send message").click()


@then(parsers.parse('the help frame confirms "{text}"'))
def help_confirmed(screen: ToolsPage, text: str) -> None:
    expect(screen.help_frame.get_by_test_id("contact-status")).to_have_text(text)


@when("I open help in a pop-up window", target_fixture="popup")
def open_popup(screen: ToolsPage) -> Page:
    return screen.open_help_popup()


@then(parsers.parse('the pop-up title starts with "{text}"'))
def popup_title(popup: Page, text: str) -> None:
    expect(popup).to_have_title(re.compile("^" + re.escape(text)))


@then(parsers.parse('expanding "{question}" in the pop-up shows "{answer}"'))
def popup_faq(popup: Page, question: str, answer: str) -> None:
    popup.get_by_text(question).click()  # expand <details>
    expect(popup.get_by_text(answer)).to_be_visible()


@then("after closing the pop-up the tools page is unaffected")
def popup_closed(popup: Page, screen: ToolsPage) -> None:
    popup.close()
    expect(screen.heading).to_have_text("Tools")


@given(parsers.parse("a product priced at {price:g} exists"), target_fixture="product_record")
def priced_product(
    product_factory: Callable[..., tuple[ProductData, dict[str, Any]]], price: float
) -> tuple[ProductData, dict[str, Any]]:
    return product_factory(price=price)


@when("I view that product in a new tab", target_fixture="detail")
def view_in_new_tab(
    screen: ProductsPage, product_record: tuple[ProductData, dict[str, Any]]
) -> ProductDetailPage:
    product, _ = product_record
    return screen.search(product.sku).view_in_new_tab(product.sku)


@then(parsers.parse('the new tab shows the product\'s name, SKU and the price "{price}"'))
def detail_shown(
    detail: ProductDetailPage, product_record: tuple[ProductData, dict[str, Any]], price: str
) -> None:
    product, _ = product_record
    expect(detail.heading).to_have_text(product.name)
    expect(detail.sku).to_have_text(product.sku)
    expect(detail.price).to_have_text(price)


@then(parsers.parse("{count:d} tabs are open"))
def tabs_open(browser_page: Page, count: int) -> None:
    assert len(browser_page.context.pages) == count


# ---------------------------------------------------------- notifications
@given("no notifications are shown")
def no_notifications(screen: ToolsPage) -> None:
    expect(screen.notifications).to_have_count(0)


@when("I load the notifications")
def load_notifications(screen: ToolsPage) -> None:
    screen.load_notifications()


@then(parsers.parse('the notification status is "{text}"'))
def notification_status(screen: ToolsPage, text: str) -> None:
    # No sleep: expect() retries until the delayed (~1.5 s) content arrives.
    expect(screen.notifications_status).to_have_text(text)


@then("these notifications are shown:")
def notifications_shown(screen: ToolsPage, datatable: list[list[str]]) -> None:
    expect(screen.notifications).to_have_text(
        [row["notification"] for row in table_rows(datatable)]
    )


@then("the load button is enabled again")
def load_button_enabled(screen: ToolsPage) -> None:
    expect(screen.load_notifications_button).to_be_enabled()
