# BDD (Gherkin) guide

The framework runs **Gherkin feature files** with [pytest-bdd](https://pytest-bdd.readthedocs.io/).
Scenarios are ordinary pytest tests, so everything else keeps working unchanged: fixtures,
page objects, API clients, factories, markers, parallel runs (`-n`), browsers, reruns,
Allure, redaction, failure evidence and the optional AI analysis.

BDD is **added alongside** the plain pytest tests, not instead of them. Both styles use the
same building blocks; pick per test what reads best.

| Status | Layer | Features | Scenarios |
|---|---|---|---|
| Done | UI | login, registration, products, user management, browser capabilities | 38 (same coverage as `tests/ui`) |
| Planned | UI + API integration | - | - |
| Planned | API | - | - |

## Layout

```
tests/bdd/
├── features/                    Gherkin - what the system should do (business language)
│   └── ui/
│       ├── login.feature
│       ├── registration.feature
│       ├── products.feature
│       ├── user_management.feature
│       └── browser_capabilities.feature
├── steps/
│   └── common_steps.py          steps shared by every feature (who is logged in, messages, form errors)
├── conftest.py                  makes the shared steps visible everywhere (star import)
└── ui/
    ├── conftest.py              runs every UI scenario once per --browser
    └── test_<feature>.py        scenarios("ui/<feature>.feature") + that feature's own steps
```

`bdd_features_base_dir = "tests/bdd/features"` in `pyproject.toml`, so modules refer to
features as `"ui/login.feature"`.

## Running

```bash
uv run pytest -m bdd                                   # all Gherkin scenarios
uv run pytest -m "bdd and smoke"                       # BDD smoke subset
uv run pytest -m "ui and not bdd"                      # plain UI tests only
uv run pytest tests/bdd/ui/test_products.py            # one feature
uv run pytest -m bdd -k "add_a_product"                # one scenario (test name = scenario name)
uv run pytest -m bdd --browser chromium --browser-channel chrome --headed --slowmo 500
uv run pytest -m bdd -n 4 --browser chromium --browser firefox --browser webkit
```

```powershell
powershell -File scripts\run_tests.ps1 -Suite bdd -Report
```

Markers are applied automatically: `bdd` + the layer of `tests/bdd/<layer>/` (`ui`, ...) +
`regression`. Gherkin tags become markers: `@smoke`, `@sanity` (only registered markers are
allowed - `--strict-markers`). So `-m smoke` runs the smoke tests of **both** styles, and the
`ui` / `api` / `integration` suites of the run scripts and CI include the BDD scenarios.

## Reports

In Allure each scenario appears with:

* **epic** `UI (BDD)`, **feature** = the Gherkin `Feature:` name, **story** = the `Rule:` name;
* the scenario name as title and the feature description as description;
* every Gherkin step as an Allure step (`Given I am logged in as an admin`), with the page-object
  steps nested inside it; the failing Gherkin step is marked as failed;
* on failure, the usual evidence: screenshot, Playwright trace, redacted DOM snapshot,
  redacted API exchanges.

## Writing a scenario

1. Write or extend a `.feature` file in business language. Keep one behaviour per scenario.
2. Run it: an undefined step fails with a ready-to-paste snippet, e.g.

   ```
   Undefined step in 'ui\products.feature', scenario 'Add a product':
       When I archive the product
   Add a step definition in the feature's test module (or tests/bdd/steps/ if shared).
       @when(parsers.parse('I archive the product'))
       def _(...) -> None: ...
   ```
3. Implement the step in the feature's test module - or in `tests/bdd/steps/` when two
   features need it. Steps call page objects, factories and the backdoor; **no locators in steps**.

```python
@when(parsers.parse('I search for "{text}"'))
def search(screen: ProductsPage, text: str) -> None:
    screen.search(text)
```

### Conventions

| Topic | Rule |
|---|---|
| Accounts | Named by role: `I am logged in as an admin`, `the "admin" account`. Passwords come from settings (`.env`) - **never** write a password, token or key in a feature file (a self-test checks this). |
| Test data | Created per scenario through factories (`a product exists`, `a user account created for this scenario`) and cleaned up automatically; shared seed data is only read. |
| Passing state between steps | `target_fixture`: `browser_page` = the Playwright page, `screen` = the page object in focus, plus named results (`product_record`, `new_user`, `dialog`, ...). When a step returns one thing but also moves to another page, call `focus(request, page_object)`. |
| Data-driven | `Scenario Outline` + `Examples` (see registration validation) or a data table (`| field | value |`). |
| Values the scenario only knows at run time | Write a placeholder in the table/text, e.g. `<the product name>`, and replace it in the step. |
| Parallel safety | Assert properties of lists (every row matches), not totals - other tests run at the same time. |
| Shared steps | A step is registered only in the module that defines it, or in a `conftest.py` that star-imports it. Importing a step function into another test module does **not** register it. |

### Feature file template

```gherkin
Feature: <capability>
  As a <role>
  I want <goal>
  So that <benefit>

  Background:
    Given I am logged in as an admin

  @smoke
  Scenario: <one behaviour>
    Given <state>
    When <action>
    Then <observable outcome>
```

## Why pytest-bdd (and not behave)

| | pytest-bdd | behave |
|---|---|---|
| Runner | pytest - same as the rest of the framework | own runner |
| Fixtures, xdist, reruns, pytest-playwright, Allure plugin | work as-is | separate setup for each |
| Step state | fixtures (`target_fixture`) | global `context` object |

## Limits

* pytest-playwright picks browsers for tests that request a browser fixture at collection
  time; BDD steps resolve fixtures later. `tests/bdd/ui/conftest.py` therefore requests
  `browser_name` for every UI scenario. Keep that file when adding UI features.
* Step definitions are matched by text; keep wording consistent (reuse existing steps
  before adding near-duplicates).
