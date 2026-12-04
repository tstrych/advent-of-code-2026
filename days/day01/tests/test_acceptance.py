"""Acceptance tests for day 01: the puzzle examples."""

from collections.abc import Callable

import pytest

from days.conftest import DayFiles
from days.day01.solution import solve
from lib.answer import Answer

pytestmark = pytest.mark.acceptance


@pytest.mark.parametrize(
    ("part", "solver"),
    [("p1", solve.part1), ("p2", solve.part2)],
)
def test_examples_match(
    day_files: DayFiles,
    part: str,
    solver: Callable[[solve.Puzzle], Answer],
) -> None:
    """Every example with an expected answer for the part is reproduced."""
    for name, parts in day_files.answers().items():
        if name.startswith("example") and part in parts:
            puzzle = solve.parse(day_files.text(name))
            assert str(solver(puzzle)) == str(parts[part])
