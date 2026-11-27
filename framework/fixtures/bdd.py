"""BDD (Gherkin) support on top of pytest-bdd.

Feature files live in ``tests/bdd/features`` and run as ordinary pytest tests, so every
framework feature keeps working unchanged: fixtures, markers, xdist, reruns, Allure,
redaction, failure attachments and the optional AI analysis.

This plugin adds what pytest-bdd does not do for us:

* every Gherkin step becomes an Allure step ("Given I am logged in as an admin"), with the
  page-object steps nested inside it;
* the Allure test title is the scenario name (the feature/story labels are set in
  ``framework.fixtures.reporting``);
* fixtures that steps requested are made visible to the failure-attachment hooks
  (pytest-bdd resolves them lazily, so pytest does not list them in ``item.funcargs``);
* an undefined step fails with the exact snippet to add, instead of a bare lookup error.
"""

from __future__ import annotations

import contextlib
from types import TracebackType
from typing import Any

import allure
import pytest

from framework.core.redaction import get_redactor

_OPEN_STEP = pytest.StashKey[Any]()


def _step_title(step: Any) -> str:
    return get_redactor().redact_text(f"{step.keyword} {step.name}")


# Cheap, side-effect-free fixtures the reporting hooks look for: the folder where
# pytest-playwright keeps screenshots/traces, and the per-test API exchange log.
_EVIDENCE_FIXTURES = ("output_path", "api_log")


def _remember_fixtures(request: pytest.FixtureRequest, values: dict[str, Any]) -> None:
    """Expose fixtures the steps used (pages, API logs) to the reporting hooks.

    pytest only lists fixtures requested up front in ``item.funcargs``; pytest-bdd
    resolves step fixtures later with ``getfixturevalue``, so we add them here."""
    funcargs = getattr(request.node, "funcargs", None)
    if funcargs is None:
        return
    for name, value in values.items():
        funcargs.setdefault(name, value)
    for name in _EVIDENCE_FIXTURES:
        if name not in funcargs:
            # FixtureLookupError: plugin not active (e.g. a run without pytest-playwright)
            with contextlib.suppress(pytest.FixtureLookupError):
                funcargs[name] = request.getfixturevalue(name)


def _close_step(
    request: pytest.FixtureRequest,
    exc: BaseException | None = None,
) -> None:
    step_context = request.node.stash.get(_OPEN_STEP, None)
    if step_context is None:
        return
    del request.node.stash[_OPEN_STEP]
    tb: TracebackType | None = exc.__traceback__ if exc else None
    step_context.__exit__(type(exc) if exc else None, exc, tb)


def pytest_bdd_before_scenario(request: pytest.FixtureRequest, feature: Any, scenario: Any) -> None:
    allure.dynamic.title(scenario.name)
    if feature.description:
        allure.dynamic.description(feature.description)


def pytest_bdd_before_step(
    request: pytest.FixtureRequest, feature: Any, scenario: Any, step: Any, step_func: Any
) -> None:
    step_context = allure.step(_step_title(step))
    step_context.__enter__()
    request.node.stash[_OPEN_STEP] = step_context


def pytest_bdd_after_step(
    request: pytest.FixtureRequest,
    feature: Any,
    scenario: Any,
    step: Any,
    step_func: Any,
    step_func_args: dict[str, Any],
) -> None:
    _remember_fixtures(request, step_func_args)
    _close_step(request)


def pytest_bdd_step_error(
    request: pytest.FixtureRequest,
    feature: Any,
    scenario: Any,
    step: Any,
    step_func: Any,
    step_func_args: dict[str, Any],
    exception: Exception,
) -> None:
    _remember_fixtures(request, step_func_args)
    _close_step(request, exception)


def pytest_bdd_step_func_lookup_error(
    request: pytest.FixtureRequest, feature: Any, scenario: Any, step: Any, exception: Exception
) -> None:
    _close_step(request, exception)
    _remember_fixtures(request, {})
    message = (
        f"Undefined step in '{feature.rel_filename}', scenario '{scenario.name}':\n"
        f"    {step.keyword} {step.name}\n"
        f"Add a step definition in the feature's test module (or tests/bdd/steps/ if shared).\n"
        f"Steps imported from another module are NOT registered - pytest-bdd registers a\n"
        f"step only in the module that defines it (or a conftest that star-imports it):\n"
        f"    @{step.type}(parsers.parse({step.name!r}))\n"
        f"    def _(...) -> None: ..."
    )
    with allure.step(_step_title(step)):  # show the undefined step as the failed one
        pytest.fail(message, pytrace=False)
