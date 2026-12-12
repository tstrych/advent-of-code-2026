"""Gate canaries: every advent-of-code-lint stage reports a minimal violation planted in a toy day.

The canary day (days/day97) is planted in an isolated project copy (tests/isolation.py) and every stage runs inside
that copy, so this checkout's own gate and other test runs never see it. Path stages are called on the planted
modules; repo stages scan the whole copy, which now holds the canary. A last test fails when a stage is registered
without a canary.
"""

from __future__ import annotations

import tomllib

import pytest

from config.settings import project_root
from tests.isolation import IsolatedProject
from tests.lint.canaries import Canary, path_canaries, repo_canaries
from tools.day_files import day_dir, solution_dir
from tools.lint.quality import path_stages, repo_stages

pytestmark = pytest.mark.functional

CANARY_DAY = 97
PACKAGE_DOCSTRING = '"""Canary package."""\n'


def plant(project: IsolatedProject, canary: Canary) -> list[str]:
    """Write the canary's modules into the copy's days/day97/solution/ (packages included); copy-relative paths."""
    package = solution_dir(CANARY_DAY)
    package.mkdir(parents=True)
    for init in (day_dir(CANARY_DAY) / "__init__.py", package / "__init__.py"):
        init.write_text(PACKAGE_DOCSTRING)
    modules = [package / f"{name}.py" for name in canary.modules]
    for target, source in zip(modules, canary.modules.values(), strict=True):
        target.write_text(source)
    return [project.relative(module) for module in modules]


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
def test_path_stage_reports_its_canary(label: str, isolated_project: IsolatedProject) -> None:
    """The stage, run on the planted modules only, names the expected code for them."""
    canary = path_canaries()[label]
    planted = plant(isolated_project, canary)
    issues = isolated_project.probe("path-stage", label, *planted)
    assert reported(issues, canary), f"{label.strip()} stayed silent on its canary: {issues}"


@pytest.mark.parametrize("label", sorted(repo_canaries()), ids=str.strip)
def test_repo_stage_reports_its_canary(label: str, isolated_project: IsolatedProject) -> None:
    """The whole-repository stage, run over the copy that holds the canary day, names the expected code for it."""
    canary = repo_canaries()[label]
    plant(isolated_project, canary)
    issues = isolated_project.probe("repo-stage", label)
    assert reported(issues, canary), f"{label.strip()} stayed silent on its canary: {issues}"


@pytest.mark.parametrize("api", banned_apis())
def test_every_banned_api_is_reported(api: str, isolated_project: IsolatedProject) -> None:
    """Each TID251 family (sys, re, subprocess, datetime, wall-clock time) is refused outside its home."""
    canary = Canary(modules={"banned": banned_use(api)}, expected="TID251")
    planted = plant(isolated_project, canary)
    found = reported(isolated_project.probe("path-stage", "ruff", *planted), canary)
    assert any(f"`{api}`" in issue for issue in found), f"TID251 stayed silent on {api}: {found}"


def test_every_stage_has_a_canary() -> None:
    """A stage registered in tools/lint/quality.py without a canary (or a canary for no stage) fails here."""
    registered = {*path_stages(), *repo_stages()}
    assert registered == {*path_canaries(), *repo_canaries()}
