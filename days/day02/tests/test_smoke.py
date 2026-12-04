"""Smoke tests: the solution imports and parses the smallest example."""

from typing import Final

import pytest

from days.day02.solution import solve as solve_module
from days.day02.solution.colors import Color

pytestmark = pytest.mark.smoke

SMALLEST_EXAMPLE: Final = "obbvb\n"
SMALLEST_PROGRAM: Final = (
    Color.ORANGE,
    Color.BLUE,
    Color.BLUE,
    Color.VIOLET,
    Color.BLUE,
)


def test_entry_points_are_callable() -> None:
    """The module exposes parse and both parts."""
    assert callable(solve_module.parse)
    assert callable(solve_module.part1)
    assert callable(solve_module.part2)


def test_parse_smallest_example() -> None:
    """Parsing yields a tuple of colours."""
    puzzle = solve_module.parse(SMALLEST_EXAMPLE)
    assert isinstance(puzzle, tuple)
    assert len(puzzle) == len(SMALLEST_PROGRAM)
    assert all(isinstance(color, Color) for color in puzzle)
    assert puzzle == SMALLEST_PROGRAM
