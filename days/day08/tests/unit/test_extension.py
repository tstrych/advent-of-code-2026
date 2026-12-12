"""Tests for the forward extension of the letters."""

import pytest

from days.day08.solution.extension import extend

pytestmark = pytest.mark.unit


def test_three_steps_of_abcde() -> None:
    """Steps 1 to 3 on abcde give abcdeacbedc."""
    minimum = 11
    assert extend("abcde", minimum).startswith("abcdeacbedc")


def test_stops_once_minimum_reached() -> None:
    """Extension stops at the first step that reaches the minimum."""
    assert extend("abcde", 5) == "abcde"
    assert extend("abcde", 6) == "abcdea"


def test_step_ten_ends_in_d() -> None:
    """After step 10 the 60th letter is d."""
    minimum = 60
    assert extend("abcde", minimum)[minimum - 1] == "d"


def test_seed_too_short() -> None:
    """A one-letter seed cannot perform step 2."""
    with pytest.raises(ValueError, match="step 2"):
        extend("a", 10)
