"""Day 10 smoke test: the examples run end to end."""

import pytest

from days.conftest import DayFiles
from days.day10.solution import solve

pytestmark = pytest.mark.smoke

BUDGET_SECONDS = 1.0


def test_examples_run_under_budget(day_files: DayFiles) -> None:
    """Every example finishes quickly."""
    seconds = day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})
    assert all(spent < BUDGET_SECONDS for spent in seconds.values())
