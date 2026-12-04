"""pytest plugin loaded by aoc-test (`-p tests.beartype_plugin`): runtime type checks of whole packages."""

from __future__ import annotations

import pytest
from beartype import BeartypeConf
from beartype.claw import beartype_packages

BEARTYPE_OPTION = "--beartype-packages"
PEP484_NUMERIC_TOWER = BeartypeConf(is_pep484_tower=True)


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the option (same spelling as the pytest-beartype plugin)."""
    parser.addoption(
        BEARTYPE_OPTION,
        default="",
        help="comma-separated packages whose annotations beartype checks at runtime",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Install the beartype import hook before any test module imports the checked packages."""
    packages = str(config.getoption(BEARTYPE_OPTION))
    names = tuple(name.strip() for name in packages.split(",") if name.strip())
    if names:
        beartype_packages(names, conf=PEP484_NUMERIC_TOWER)
