"""Unit tests of reachability."""

import pytest

from days.day05.solution import solve
from days.day05.solution.constants import DISPLAY_MAX, PART1_PRESSES
from days.day05.solution.reach import reachable, reachable_capped
from days.day05.tests.unit.tables import numbers

pytestmark = pytest.mark.unit

EXAMPLE_LINE = "[9] [*9] [/2] [1->9] [oct] [bksp]"
EXAMPLE_VALUES = numbers("0 1 2 4 5 8 9 11 13 36 40 49 81 89 99 119 121 143 729 819 891 999")
TWO_DIGIT_CEILING = 99
SMALL_CEILING = 20
START_FIVE = 5


def test_reachable_without_buttons() -> None:
    """No buttons leave only the start."""
    assert reachable(0, (), PART1_PRESSES) == numbers("0")


def test_reachable_without_presses() -> None:
    """No presses leave only the start."""
    assert reachable(0, solve.parse("[5]"), 0) == numbers("0")


def test_reachable_append() -> None:
    """Appending five three times gives four values."""
    assert reachable(0, solve.parse("[5]"), PART1_PRESSES) == numbers("0 5 55 555")


def test_reachable_frontier_empties() -> None:
    """Backspace from seven reaches only zero."""
    assert reachable(7, solve.parse("[bksp]"), PART1_PRESSES) == numbers("7 0")


def test_reachable_capped_divide_only() -> None:
    """Dividing zero stays at zero."""
    assert reachable_capped(0, solve.parse("[/2]"), DISPLAY_MAX) == numbers("0")


def test_reachable_capped_append_nines() -> None:
    """Nines stop at four digits."""
    assert reachable_capped(0, solve.parse("[9]"), DISPLAY_MAX) == numbers("0 9 99 999 9999")


def test_reachable_capped_two_digit_ceiling() -> None:
    """A two-digit ceiling cuts the nines short."""
    assert reachable_capped(0, solve.parse("[9]"), TWO_DIGIT_CEILING) == numbers("0 9 99")


def test_reachable_capped_doubling() -> None:
    """Doubling from five stops at the ceiling."""
    assert reachable_capped(START_FIVE, solve.parse("[*2]"), SMALL_CEILING) == numbers("5 10 20")


def test_reachable_matches_puzzle_example() -> None:
    """The example's twenty-two values come out of literal button text."""
    assert reachable(0, solve.parse(EXAMPLE_LINE), PART1_PRESSES) == EXAMPLE_VALUES
