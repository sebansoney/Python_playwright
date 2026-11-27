"""Self-tests for the BDD plumbing (framework/core/bdd.py, framework/fixtures/bdd.py)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from config.settings import Settings
from framework.core.paths import PROJECT_ROOT

FEATURES_DIR = PROJECT_ROOT / "tests" / "bdd" / "features"


def test_plain_test_has_no_scenario(request: pytest.FixtureRequest) -> None:
    from framework.core.bdd import bdd_scenario

    assert bdd_scenario(request.node) is None


def test_scenario_of_a_generated_bdd_test_is_found() -> None:
    from pytest_bdd import scenario

    from framework.core.bdd import bdd_scenario

    @scenario("ui/login.feature", "Admin logs in with valid credentials")
    def test_generated() -> None: ...

    found = bdd_scenario(SimpleNamespace(obj=test_generated))  # type: ignore[arg-type]
    assert found is not None
    assert found.name == "Admin logs in with valid credentials"
    assert found.feature.name == "Login and logout"


@pytest.mark.parametrize("feature", sorted(FEATURES_DIR.rglob("*.feature")), ids=lambda p: p.name)
def test_feature_files_never_contain_secrets(feature: Path, settings: Settings) -> None:
    """Accounts are named by role; passwords and keys must come from settings (.env)."""
    text = feature.read_text(encoding="utf-8")
    leaked = [s for s in settings.secret_values() if s and len(s) >= 4 and s in text]
    assert not leaked, f"{feature.name} contains a configured secret value"
    for marker in ("Bearer ", "sk-ant-", "eyJ"):  # auth header, API key, JWT
        assert marker not in text, f"{feature.name} contains '{marker}'"


def test_every_feature_file_is_bound_to_a_test_module() -> None:
    """A feature nobody calls scenarios() for would silently never run."""
    bound = {
        line.split('"')[1]
        for module in (PROJECT_ROOT / "tests" / "bdd").rglob("test_*.py")
        for line in module.read_text(encoding="utf-8").splitlines()
        if line.startswith("scenarios(")
    }
    features = {p.relative_to(FEATURES_DIR).as_posix() for p in FEATURES_DIR.rglob("*.feature")}
    assert features <= bound, f"features without scenarios(): {sorted(features - bound)}"
