"""Performance test: the pairwise count stays fast on the real input."""

import time
from typing import Final

import pytest

from days.conftest import DayFiles
from days.day03.solution import solve

pytestmark = pytest.mark.performance

LIMIT_SECONDS: Final = 10


def test_part2_is_fast(day_files: DayFiles) -> None:
    """Part two on the real input finishes within the limit."""
    puzzle = solve.parse(day_files.text("input.txt"))
    started = time.perf_counter()
    solve.part2(puzzle)
    assert time.perf_counter() - started < LIMIT_SECONDS
