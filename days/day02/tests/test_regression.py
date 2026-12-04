"""Regression tests: the accepted answers on the real input stay reproduced."""

from typing import Final

import pytest

from days.conftest import DayFiles
from days.day02.solution import solve

pytestmark = pytest.mark.regression

INPUT_NAME: Final = "input.txt"


def test_part1_accepted_answer(day_files: DayFiles) -> None:
    """Part one still gives the accepted answer."""
    puzzle = solve.parse(day_files.text(INPUT_NAME))
    expected = day_files.answers()[INPUT_NAME]["p1"]
    assert str(solve.part1(puzzle)) == str(expected)


def test_part2_accepted_answer(day_files: DayFiles) -> None:
    """Part two still gives the accepted answer."""
    puzzle = solve.parse(day_files.text(INPUT_NAME))
    expected = day_files.answers()[INPUT_NAME]["p2"]
    assert str(solve.part2(puzzle)) == str(expected)
