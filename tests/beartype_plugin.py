"""pytest plugin loaded by advent-of-code-test (`-p tests.beartype_plugin`): runtime type checks of whole packages.

The import hook goes in before the conftest files load, so modules they import are checked too.
"""

from __future__ import annotations

import pytest
from beartype import BeartypeConf
from beartype.claw import beartype_packages

BEARTYPE_OPTION = "--beartype-packages"
BEARTYPE_DEST = "beartype_packages"
PEP484_NUMERIC_TOWER = BeartypeConf(is_pep484_tower=True)


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the option (same spelling as the pytest-beartype plugin)."""
    parser.addoption(
        BEARTYPE_OPTION,
        dest=BEARTYPE_DEST,
        default="",
        help="comma-separated packages whose annotations beartype checks at runtime",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_load_initial_conftests(early_config: pytest.Config) -> None:
    """Install the beartype import hook before any conftest or test module imports the checked packages."""
    packages = str(getattr(early_config.known_args_namespace, BEARTYPE_DEST, ""))
    names = tuple(name.strip() for name in packages.split(",") if name.strip())
    if names:
        beartype_packages(names, conf=PEP484_NUMERIC_TOWER)
