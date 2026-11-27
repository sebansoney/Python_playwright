"""Shared BDD steps.

pytest-bdd registers step definitions as fixtures, so importing a step module here
makes its steps available to every feature below tests/bdd/.
"""

from tests.bdd.steps.common_steps import *  # noqa: F403
