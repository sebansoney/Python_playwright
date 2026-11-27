"""Step definitions for features/ui/products.feature (mirrors tests/ui/test_products.py)."""

from collections.abc import Callable
from typing import Any

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenarios, then, when

from framework.components.dialogs import NextDialog
from framework.data.backdoor import Backdoor
from framework.data.cleanup import CleanupRegistry
from framework.data.factories import ProductData, build_product
from framework.pages import ProductFormPage, ProductsPage
from framework.pages.products_page import SORT_LABELS
from tests.bdd.steps.common_steps import focus, table_rows

scenarios("ui/products.feature")

ProductFactory = Callable[..., tuple[ProductData, dict[str, Any]]]

_PRODUCT_FIELDS: dict[str, tuple[str, Callable[[str], Any]]] = {
    "Name": ("name", str),
    "SKU": ("sku", str),
    "Category": ("category", str),
    "Price": ("price", float),
    "Stock": ("stock", int),
    "Description": ("description", str),
}
_SORT_KEYS = {label: key for key, label in SORT_LABELS.items()}


def product_overrides(datatable: list[list[str]]) -> dict[str, Any]:
    """| field | value | table -> build_product() keyword arguments."""
    overrides = {}
    for row in table_rows(datatable):
        attribute, convert = _PRODUCT_FIELDS[row["field"]]
        overrides[attribute] = convert(row["value"])
    return overrides


def _with_product_name(text: str, product: ProductData) -> str:
    return text.replace("<the product name>", product.name)


# ----------------------------------------------------------------- givens
@given("a product exists", target_fixture="product_record")
def product_exists(product_factory: ProductFactory) -> tuple[ProductData, dict[str, Any]]:
    return product_factory()


@given("a product exists with:", target_fixture="product_record")
def product_exists_with(
    product_factory: ProductFactory, datatable: list[list[str]]
) -> tuple[ProductData, dict[str, Any]]:
    return product_factory(**product_overrides(datatable))


# ------------------------------------------------------------------ whens
@when(parsers.parse('I search for "{text}"'))
def search(screen: ProductsPage, text: str) -> None:
    screen.search(text)


@when("I apply these filters:")
def apply_filters(screen: ProductsPage, datatable: list[list[str]]) -> None:
    values = {row["filter"]: row["value"] for row in table_rows(datatable)}
    screen.apply_filters(
        category=values.get("Category"),
        min_price=float(values["Min price"]) if "Min price" in values else None,
        max_price=float(values["Max price"]) if "Max price" in values else None,
        in_stock_only=values["In stock only"] == "yes" if "In stock only" in values else None,
        sort=_SORT_KEYS[values["Sort by"]] if "Sort by" in values else None,
    )


@when("I add a new product with:", target_fixture="product")
def add_product(
    request: pytest.FixtureRequest,
    screen: ProductsPage,
    datatable: list[list[str]],
    backdoor: Backdoor,
    cleanup: CleanupRegistry,
) -> ProductData:
    product = build_product(**product_overrides(datatable))
    cleanup.add(f"delete product {product.sku}", backdoor.delete_product_by_sku, product.sku)
    form = screen.open_add_product()
    form.fill(product).save()
    focus(request, form)  # invalid data keeps the form open: error steps read screen.form
    return product


@when("I add a new product with the existing product's SKU", target_fixture="screen")
def add_duplicate_sku(
    screen: ProductsPage, product_record: tuple[ProductData, dict[str, Any]]
) -> ProductFormPage:
    existing, _ = product_record
    form = screen.open_add_product()
    form.fill(build_product(sku=existing.sku)).save()
    return form


@when("I open the product for editing", target_fixture="product_form")
def open_edit(
    screen: ProductsPage, product_record: tuple[ProductData, dict[str, Any]]
) -> ProductFormPage:
    product, _ = product_record
    return screen.search(product.sku).open_edit(product.sku)


@when(parsers.parse('I change "{field1}" to "{value1}" and "{field2}" to "{value2}" and save'))
def change_and_save(
    product_form: ProductFormPage, field1: str, value1: str, field2: str, value2: str
) -> None:
    product_form.form.fill(field1, value1).fill(field2, value2)
    product_form.save()


@when(
    parsers.re(r"I delete the product and (?P<choice>confirm|cancel) the dialog"),
    target_fixture="dialog",
)
def delete_product(
    screen: ProductsPage, product_record: tuple[ProductData, dict[str, Any]], choice: str
) -> NextDialog:
    product, _ = product_record
    return screen.search(product.sku).delete(product.sku, confirm=choice == "confirm")


# ------------------------------------------------------------------ thens
@then(parsers.parse('the product "{sku}" is listed'))
def product_listed(screen: ProductsPage, sku: str) -> None:
    expect(screen.row(sku)).to_be_visible()


@then(parsers.parse('the product "{sku}" is not listed'))
def product_not_listed(screen: ProductsPage, sku: str) -> None:
    expect(screen.row(sku)).to_have_count(0)


@then(parsers.parse('every listed product name contains "{text}"'))
def names_contain(screen: ProductsPage, text: str) -> None:
    names = screen.table.column_values("Name")
    assert names, "no products listed"
    assert all(text.lower() in name.lower() for name in names), names


@then(parsers.parse("{count:d} products are found"))
def results_count(screen: ProductsPage, count: int) -> None:
    screen.expect_results_count(count)


@then(parsers.parse('I see the empty-state text "{text}"'))
def empty_state(screen: ProductsPage, text: str) -> None:
    expect(screen.empty_state).to_have_text(text)


@then(parsers.parse('every listed product has the category "{category}"'))
def all_in_category(screen: ProductsPage, category: str) -> None:
    assert set(screen.table.column_values("Category")) == {category}


@then("every listed product is in stock")
def all_in_stock(screen: ProductsPage) -> None:
    stock = screen.table.column_values("Stock")
    assert all(int(value) > 0 for value in stock), stock


@then("the listed prices are in ascending order")
def prices_ascending(screen: ProductsPage) -> None:
    prices = [float(p) for p in screen.table.column_values("Price")]
    assert prices == sorted(prices), f"not sorted by price ascending: {prices}"


@then("at least one product is listed")
def some_listed(screen: ProductsPage) -> None:
    assert screen.table.column_values("Price"), "expected at least one product"


@then(parsers.parse("every listed price is between {low:g} and {high:g}"))
def prices_between(screen: ProductsPage, low: float, high: float) -> None:
    prices = [float(p) for p in screen.table.column_values("Price")]
    assert all(low <= p <= high for p in prices), prices


@then(parsers.parse('I see the filter error "{text}"'))
def filter_error(screen: ProductsPage, text: str) -> None:
    expect(screen.filter_errors).to_have_text(text)


@then("searching for the new product shows:")
def new_product_row(screen: Any, product: ProductData, datatable: list[list[str]]) -> None:
    _expect_row(screen, product, datatable)


@then("searching for the product shows:")
def product_row(
    screen: ProductsPage,
    product_record: tuple[ProductData, dict[str, Any]],
    datatable: list[list[str]],
) -> None:
    _expect_row(screen, product_record[0], datatable)


def _expect_row(screen: Any, product: ProductData, datatable: list[list[str]]) -> None:
    products = ProductsPage(screen.page).expect_loaded()  # saving returned to the list
    products.search(product.sku)
    row = products.row(product.sku)
    for cell in table_rows(datatable):
        expected = _with_product_name(cell["value"], product)
        expect(products.table.cell(row, cell["column"])).to_have_text(expected)


@then(parsers.parse('the "{field}" field holds "{value}"'))
def field_holds(product_form: ProductFormPage, field: str, value: str) -> None:
    product_form.form.expect_value(field, value)


@then(parsers.parse("the stored product has price {price:g} and stock {stock:d}"))
def stored_product(
    backdoor: Backdoor,
    product_record: tuple[ProductData, dict[str, Any]],
    price: float,
    stock: int,
) -> None:
    stored = backdoor.get_product(product_record[1]["id"])
    assert stored is not None
    assert (stored["price"], stored["stock"]) == (price, stock)


@then(parsers.parse('the dialog asked "{message}"'))
def dialog_message(
    dialog: NextDialog, product_record: tuple[ProductData, dict[str, Any]], message: str
) -> None:
    assert dialog.message == _with_product_name(message, product_record[0])


@then("the dialog was shown")
def dialog_shown(dialog: NextDialog) -> None:
    assert dialog.was_shown


@then("the product is still listed")
def still_listed(screen: ProductsPage, product_record: tuple[ProductData, dict[str, Any]]) -> None:
    expect(screen.row(product_record[0].sku)).to_be_visible()


@then(parsers.re(r"the product (?P<state>no longer exists|still exists)"))
def stored_state(
    backdoor: Backdoor, product_record: tuple[ProductData, dict[str, Any]], state: str
) -> None:
    stored = backdoor.get_product(product_record[1]["id"])
    assert (stored is None) == (state == "no longer exists"), stored
