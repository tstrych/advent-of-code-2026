"""Performance test on the real input."""

import time
from collections.abc import Callable

import pytest

from days.conftest import DayFiles
from days.day10.solution import solve
from lib.answer import Answer

pytestmark = pytest.mark.performance

PART1_SECONDS = 5.0
PART2_SECONDS = 20.0


def _seconds(solver: Callable[[solve.Puzzle], Answer], puzzle: solve.Puzzle) -> float:
    started = time.perf_counter()
    solver(puzzle)
    return time.perf_counter() - started


def test_real_input_speed(day_files: DayFiles) -> None:
    """Both parts stay inside their budgets."""
    puzzle = solve.parse(day_files.text("input.txt"))
    assert _seconds(solve.part2, puzzle) < PART2_SECONDS
    assert _seconds(solve.part1, puzzle) < PART1_SECONDS
