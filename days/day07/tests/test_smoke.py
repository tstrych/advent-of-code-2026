"""Every example runs end to end quickly."""

import pytest

from days.conftest import DayFiles
from days.day07.solution import solve

pytestmark = pytest.mark.smoke

BUDGET_SECONDS = 1.0


def test_examples_run_within_budget(day_files: DayFiles) -> None:
    """Each example with an expected answer finishes under the budget."""
    seconds = day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})
    assert all(spent < BUDGET_SECONDS for spent in seconds.values())
