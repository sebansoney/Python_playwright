"""Tiny helpers shared by the BDD and reporting plugins (kept outside framework.fixtures so
plugins can import them without importing another plugin module early)."""

from __future__ import annotations

from typing import Any

import pytest

try:  # pytest-bdd >= 9 keeps the scenario of each generated test in a registry
    from pytest_bdd.scenario import scenario_wrapper_template_registry as _registry
except ImportError:  # pragma: no cover - pytest-bdd not installed / older layout
    _registry = None


def bdd_scenario(item: pytest.Item) -> Any | None:
    """The pytest-bdd ``ScenarioTemplate`` behind a collected test, or None for plain tests."""
    function = getattr(item, "obj", None)
    if function is None:
        return None
    if _registry is not None:
        try:
            found = _registry.get(function)
        except TypeError:  # unhashable / not weak-referenceable object
            found = None
        if found is not None:
            return found
    return getattr(function, "__scenario__", None)  # pytest-bdd 8 layout
