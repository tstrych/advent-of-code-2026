"""Policy: every solved day keeps a test suite with every required kind, and its last aoc-test run was green.

A day counts as solved once output/answers.json holds an answer for input.txt. Its days/dayNN/tests/ folder
must have, for each kind in settings().testing.required_day_kinds, a module declaring
`pytestmark = pytest.mark.<kind>`, and output/tests.json (written by `aoc-test N`) must say green.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from config.settings import project_root, settings
from tools.answers import load_answers
from tools.day_files import day_dir, output_dir
from tools.kinds import load_summary

pytestmark = pytest.mark.acceptance

MARKER_PATH = ("pytest", "mark")


def solved_days() -> list[int]:
    """Days with an accepted answer for the real input."""
    days_root = project_root() / settings().paths.days
    folders = sorted(days_root.glob("day[0-9][0-9]"))
    numbers = [int(folder.name.removeprefix("day")) for folder in folders]
    return [day for day in numbers if load_answers(day).get(settings().paths.input_file)]


def declared_kind(module: Path) -> str:
    """The kind in a module-level `pytestmark = pytest.mark.<kind>`, or "" when there is none."""
    for statement in ast.parse(module.read_text()).body:
        if not isinstance(statement, ast.Assign) or not isinstance(statement.value, ast.Attribute):
            continue
        targets = [target.id for target in statement.targets if isinstance(target, ast.Name)]
        owner = statement.value.value
        if targets == ["pytestmark"] and ast.unparse(owner) == ".".join(MARKER_PATH):
            return statement.value.attr
    return ""


def suite_kinds(day: int) -> set[str]:
    """The kinds declared by the modules in days/dayNN/tests/."""
    day_tests_dir = day_dir(day) / settings().paths.day_tests
    return {declared_kind(module) for module in day_tests_dir.glob(settings().testing.day_test_files)} - {""}


def day_param(day: int) -> pytest.ParameterSet:
    """A test case named after the day, so a red case says which day lacks its suite."""
    return pytest.param(day, id=day_dir(day).name)


@pytest.mark.parametrize("day", [day_param(day) for day in solved_days()])
def test_solved_day_has_green_suite(day: int) -> None:
    """Every required kind has a module, and the day's last aoc-test run was green."""
    required = set(settings().testing.required_day_kinds)
    missing = ", ".join(sorted(required - suite_kinds(day)))
    assert not missing, f"{day_dir(day).name}/tests lacks a module for: {missing}"
    summary_file = output_dir(day) / settings().paths.tests_summary
    rerun = f"run `uv run aoc-test {day}`"
    assert summary_file.exists(), f"{summary_file.relative_to(project_root())} missing: {rerun}"
    assert load_summary(day)["green"], f"{summary_file.relative_to(project_root())} is red: {rerun} and fix it"
