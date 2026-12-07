"""Smoke test: every example runs end to end quickly."""

import pytest

from days.conftest import DayFiles
from days.day06.solution import solve

pytestmark = pytest.mark.smoke

BUDGET_SECONDS = 1.0


def test_examples_finish_within_budget(day_files: DayFiles) -> None:
    """Each example is parsed and solved under the budget."""
    seconds = day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})
    assert seconds
    assert all(spent < BUDGET_SECONDS for spent in seconds.values())
