"""Tests for bounded reachability."""

import pytest

from days.day05.solution.buttons.parsing import parse_button
from days.day05.solution.constants import DISPLAY_MAX
from days.day05.solution.reach import reachable, reachable_capped

pytestmark = pytest.mark.unit


def test_zero_presses_keeps_start() -> None:
    """With no presses only the start value is reachable."""
    assert reachable(0, (parse_button("5"),), 0) == frozenset((0,))


def test_presses_are_bounded() -> None:
    """Appending 5 twice reaches 5 and 55 but not 555."""
    assert reachable(0, (parse_button("5"),), 2) == frozenset((0, 5, 55))


def test_capped_divide_stays_at_start() -> None:
    """Dividing zero never leaves zero."""
    assert reachable_capped(0, (parse_button("/2"),), DISPLAY_MAX) == frozenset((0,))


def test_capped_reaches_fixpoint() -> None:
    """Appending 5 under a ceiling of 100 reaches 5 and 55 only."""
    assert reachable_capped(0, (parse_button("5"),), 100) == frozenset((0, 5, 55))


def test_distinct_values_counted_once() -> None:
    """Two routes to the same value give one entry."""
    buttons = (parse_button("*2"), parse_button("2"))
    assert reachable(1, buttons, 1) == frozenset((1, 2, 12))
