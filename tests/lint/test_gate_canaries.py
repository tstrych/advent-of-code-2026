"""Gate canaries: every aoc-lint stage reports a minimal violation planted in a throwaway day.

The day folder (days/day97) lives inside the project only for the test and is removed by the throwaway_day
fixture. Path stages are called on the planted modules; repo stages scan the whole repository, which now holds
the canary. A last test fails when a stage is registered without a canary.
"""

from __future__ import annotations

import tomllib

import pytest

from config.settings import project_root
from tests.conftest import DayReservations
from tests.lint.canaries import Canary, path_canaries, repo_canaries
from tools.day_files import day_dir, solution_dir
from tools.lint.quality import path_stages, repo_stages
from tools.lint.stages import ruff_issues

pytestmark = pytest.mark.functional

CANARY_DAY = 97
PACKAGE_DOCSTRING = '"""Canary package."""\n'


def plant(day: int, canary: Canary) -> list[str]:
    """Write the canary's modules into days/dayNN/solution/ (packages included); their repo-relative paths."""
    package = solution_dir(day)
    package.mkdir(parents=True)
    for init in (day_dir(day) / "__init__.py", package / "__init__.py"):
        init.write_text(PACKAGE_DOCSTRING)
    modules = [package / f"{name}.py" for name in canary.modules]
    for target, source in zip(modules, canary.modules.values(), strict=True):
        target.write_text(source)
    return [str(module.relative_to(project_root())) for module in modules]


def reported(issues: list[str], canary: Canary) -> list[str]:
    """The issue lines that name the canary's expected code and its day."""
    marker = f"day{CANARY_DAY}"
    return [issue for issue in issues if canary.expected in issue and marker in issue]


def banned_apis() -> list[str]:
    """The names ruff's TID251 bans ([tool.ruff.lint.flake8-tidy-imports.banned-api] in pyproject.toml)."""
    pyproject = tomllib.loads((project_root() / "pyproject.toml").read_text())
    ruff_lint = pyproject["tool"]["ruff"]["lint"]
    return sorted(ruff_lint["flake8-tidy-imports"]["banned-api"])


def banned_use(api: str) -> str:
    """A module that imports and uses `api` (a module, or module.attribute)."""
    module, _, attribute = api.partition(".")
    used = f"{module}.{attribute}" if attribute else module
    return f'"""Banned API."""\n\nimport {module}\n\nprint({used})\n'


@pytest.mark.parametrize("label", sorted(path_canaries()), ids=str.strip)
def test_path_stage_reports_its_canary(label: str, throwaway_day: DayReservations) -> None:
    """The stage, run on the planted modules only, names the expected code for them."""
    canary = path_canaries()[label]
    planted = plant(throwaway_day(CANARY_DAY), canary)
    issues = path_stages()[label](planted)
    assert reported(issues, canary), f"{label.strip()} stayed silent on its canary: {issues}"


@pytest.mark.parametrize("label", sorted(repo_canaries()), ids=str.strip)
def test_repo_stage_reports_its_canary(label: str, throwaway_day: DayReservations) -> None:
    """The whole-repository stage, with the canary day in the repo, names the expected code for it."""
    canary = repo_canaries()[label]
    plant(throwaway_day(CANARY_DAY), canary)
    issues = repo_stages()[label]()
    assert reported(issues, canary), f"{label.strip()} stayed silent on its canary: {issues}"


@pytest.mark.parametrize("api", banned_apis())
def test_every_banned_api_is_reported(api: str, throwaway_day: DayReservations) -> None:
    """Each TID251 family (sys, re, subprocess, datetime, wall-clock time) is refused outside its home."""
    canary = Canary({"banned": banned_use(api)}, "TID251")
    planted = plant(throwaway_day(CANARY_DAY), canary)
    found = reported(ruff_issues(planted), canary)
    assert any(f"`{api}`" in issue for issue in found), f"TID251 stayed silent on {api}: {found}"


def test_every_stage_has_a_canary() -> None:
    """A stage registered in tools/lint/quality.py without a canary (or a canary for no stage) fails here."""
    registered = {*path_stages(), *repo_stages()}
    assert registered == {*path_canaries(), *repo_canaries()}
