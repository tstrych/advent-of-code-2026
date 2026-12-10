"""Both parts stay fast on the real input."""

import time

import pytest

from days.conftest import DayFiles
from days.day09.solution import solve

pytestmark = pytest.mark.performance

PART1_SECONDS = 5.0
PART2_SECONDS = 10.0


def test_parts_within_budget(day_files: DayFiles) -> None:
    """The real board is solved in time."""
    board = solve.parse(day_files.text("input.txt"))
    started = time.perf_counter()
    solve.part1(board)
    between = time.perf_counter()
    solve.part2(board)
    finished = time.perf_counter()
    assert between - started < PART1_SECONDS
    assert finished - between < PART2_SECONDS
