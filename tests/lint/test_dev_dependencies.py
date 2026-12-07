"""Every dev dependency earns its place: something runs it, or it is a documented manual tool.

A package counts as wired when its name (or the name it is used by) appears in a gate stage (tools/lint), in
what advent-of-code-test runs (tools/verify/testing.py, the kind plugin, tests/, days/conftest.py, the pytest options in
pyproject.toml), in .pre-commit-config.yaml or a GitHub workflow, or as a key of settings().lint.manual_tools
with a one-line purpose.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from config.settings import project_root, settings

pytestmark = pytest.mark.acceptance

WIRING_GLOBS = (
    "tools/lint/**/*.py",
    "tools/verify/testing.py",
    "tools/verify/kind_report.py",
    "tests/**/*.py",
    "days/conftest.py",
    ".pre-commit-config.yaml",
    ".github/workflows/*.yml",
)


def pyproject_text() -> str:
    """pyproject.toml as text."""
    return (project_root() / "pyproject.toml").read_text()


def package_name(specifier: str) -> str:
    """`mypy>=2.4.1` -> `mypy`."""
    unbounded = specifier.partition(">")[0].partition("=")[0]
    return unbounded.strip()


def dev_packages() -> list[str]:
    """Package names of [dependency-groups].dev, without version bounds."""
    specifiers: list[str] = tomllib.loads(pyproject_text())["dependency-groups"]["dev"]
    return sorted(package_name(specifier) for specifier in specifiers)


def pytest_options() -> str:
    """[tool.pytest.ini_options] as text: addopts, required_plugins, timeout, ..."""
    options: dict[str, object] = tomllib.loads(pyproject_text())["tool"]["pytest"]["ini_options"]
    return "\n".join(f"{key} = {setting}" for key, setting in options.items())


def used_as(package: str) -> str:
    """The word a package shows up as where it runs: its executable or import name when that differs."""
    aliases = {"wemake-python-styleguide": "flake8", "crosshair-tool": "crosshair", "pytest-randomly": "randomly"}
    return aliases.get(package, package)


def word_char(char: str) -> str:
    """The character itself inside a name (letter, digit, `-`, `_`), else a space."""
    is_name_part = char.isalnum() or char in "-_"
    return char if is_name_part else " "


def words(text: str) -> set[str]:
    """Runs of letters, digits, `-` and `_`: package, command and module names."""
    spaced = "".join(word_char(char) for char in text)
    return set(spaced.split())


def wiring_words() -> set[str]:
    """The words of everything that runs tools; this module itself is left out, as it names every package."""
    root = project_root()
    this_module = Path(__file__).resolve()
    files = {path for pattern in WIRING_GLOBS for path in root.glob(pattern)} - {this_module}
    texts = [path.read_text() for path in sorted(files)]
    return words("\n".join([pytest_options(), *texts]))


@pytest.mark.parametrize("package", dev_packages())
def test_dev_dependency_is_wired(package: str) -> None:
    """Referenced where tools run, or listed as a manual tool; otherwise remove it (uv remove --dev)."""
    manual = settings().lint.manual_tools
    wired = used_as(package) in wiring_words()
    assert wired or package in manual, f"{package} is installed but unused"


def test_manual_tools_have_one_line_purposes() -> None:
    """Each manual tool says in one line what it is for, and is a dev dependency."""
    manual = settings().lint.manual_tools
    assert all(purpose.strip() and "\n" not in purpose for purpose in manual.values())
    assert set(manual) <= set(dev_packages())
