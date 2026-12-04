"""Policy: every day whose solution was written has a green test suite, recomputed here rather than trusted.

A day counts as written once its solution/solve.py differs from the scaffold `aoc-new` puts there
(tools/template/solve.py with the day number filled in), whether or not AoC has accepted an answer yet. Its suite
is run and judged exactly as `aoc-test N` does it (tools.verify.testing.day_suite): pytest runs, no test fails,
every required kind passes and coverage reaches the floor. Without the private puzzle files (CI) the tests that need
them skip, and a kind whose tests all skipped still counts (tools.kinds.PuzzleFiles). The committed
output/tests.json is never consulted, so a stale or hand-edited file proves nothing.
"""

from __future__ import annotations

import pytest

from config.settings import project_root, settings
from tools.day_files import day_dir, solution_files
from tools.ops.new_day import create_files
from tools.verify.testing import day_suite

pytestmark = pytest.mark.acceptance

DAY_PLACEHOLDER = "DD"
REPORT_TAIL_CHARS = 3000
SCAFFOLD_DAY = 95


def scaffold_solve(day: int) -> str:
    """solution/solve.py as `aoc-new` writes it for this day (the template with DD replaced by the day)."""
    paths = settings().paths
    template = project_root() / paths.templates / paths.solve_file
    day_text = str(day).zfill(len(DAY_PLACEHOLDER))
    return template.read_text().replace(DAY_PLACEHOLDER, day_text)


def written_days() -> list[int]:
    """Day folders whose solve.py is no longer the untouched scaffold."""
    days_root = project_root() / settings().paths.days
    folders = days_root.glob("day[0-9][0-9]")
    numbers = sorted(int(folder.name.removeprefix("day")) for folder in folders)
    return [day for day in numbers if is_written(day)]


def is_written(day: int) -> bool:
    """solution/solve.py exists and is not the scaffold any more."""
    solve = solution_files(day).solve
    return solve.is_file() and solve.read_text() != scaffold_solve(day)


def day_param(day: int) -> pytest.ParameterSet:
    """A test case named after the day, so a red case says which day's suite is red."""
    return pytest.param(day, id=day_dir(day).name)


@pytest.mark.parametrize("day", [day_param(day) for day in written_days()])
def test_written_day_has_green_suite(day: int) -> None:
    """The day's suite, run now, has no red reason: no failure, no missing kind, coverage at the floor."""
    suite = day_suite(day, [])
    folder = day_dir(day).name
    reasons = "; ".join(suite.reasons)
    report_tail = suite.report[-REPORT_TAIL_CHARS:]
    assert not suite.reasons, f"{folder}: {reasons}\n{report_tail}"


@pytest.mark.usefixtures("isolated_project")
def test_scaffolded_day_is_not_written() -> None:
    """A freshly scaffolded day (in an isolated copy) is not counted as written; editing its solve.py makes it count."""
    create_files(SCAFFOLD_DAY)
    assert SCAFFOLD_DAY not in written_days()
    solve = solution_files(SCAFFOLD_DAY).solve
    solve.write_text(f"{solve.read_text()}\n")
    assert SCAFFOLD_DAY in written_days()
