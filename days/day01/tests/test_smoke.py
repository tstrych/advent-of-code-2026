"""Smoke tests for day 01."""

import pytest

from days.day01.solution import solve
from days.day01.solution.constants import PICK_COUNT

pytestmark = pytest.mark.smoke


def test_entry_points_are_callable() -> None:
    """The module exposes its entry points and the pick count."""
    assert callable(solve.parse)
    assert callable(solve.part1)
    assert callable(solve.part2)
    assert PICK_COUNT == 3


def test_parse_returns_int_tuple() -> None:
    """A single line parses to a tuple of ints."""
    parsed = solve.parse("5\n")
    assert parsed == (5,)
    assert isinstance(parsed, tuple)
    assert all(isinstance(id_value, int) for id_value in parsed)
