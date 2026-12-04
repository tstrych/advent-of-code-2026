"""Regression tests for day 01: accepted answers on the real input."""

import pytest

from days.conftest import DayFiles
from days.day01.solution import solve

pytestmark = pytest.mark.regression


def test_part1_accepted_answer(day_files: DayFiles) -> None:
    """Part 1 still gives the accepted answer."""
    expected = day_files.answers()["input.txt"]["p1"]
    puzzle = solve.parse(day_files.text("input.txt"))
    assert str(solve.part1(puzzle)) == str(expected)


def test_part2_accepted_answer(day_files: DayFiles) -> None:
    """Part 2 still gives the accepted answer."""
    expected = day_files.answers()["input.txt"]["p2"]
    puzzle = solve.parse(day_files.text("input.txt"))
    assert str(solve.part2(puzzle)) == str(expected)
