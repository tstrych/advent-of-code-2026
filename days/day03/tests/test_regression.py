"""Regression tests: the accepted answers stay reproducible."""

import pytest

from days.conftest import DayFiles
from days.day03.solution import solve

pytestmark = pytest.mark.regression


@pytest.mark.parametrize("part", [1, 2])
def test_accepted_answer(day_files: DayFiles, part: int) -> None:
    """The real input still gives the accepted answer."""
    puzzle = solve.parse(day_files.text("input.txt"))
    solver = {1: solve.part1, 2: solve.part2}[part]
    expected = day_files.answers()["input.txt"][f"p{part}"]
    assert str(solver(puzzle)) == str(expected)
