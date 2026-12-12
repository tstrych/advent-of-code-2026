"""Tests for pressing buttons."""

import pytest

from days.day05.solution.buttons.parsing import parse_button
from days.day05.solution.buttons.pressing import press, press_capped
from days.day05.solution.constants import DISPLAY_MAX

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("token", "screen", "expected"),
    [
        ("3", 0, 3),
        ("3", 3, 33),
        ("*11", 0, 0),
        ("*11", 123, 1353),
        ("/7", 118, 16),
        ("/7", 16, 2),
        ("1->8", 101, 808),
        ("0->8", 0, 8),
        ("9->0", 90, 0),
        ("oct", 123, 173),
        ("oct", 173, 255),
        ("oct", 0, 0),
        ("bksp", 26, 2),
        ("bksp", 2, 0),
        ("bksp", 0, 0),
    ],
)
def test_press(token: str, screen: int, expected: int) -> None:
    """Each button transforms the value as the puzzle describes."""
    assert press(screen, parse_button(token)) == expected


@pytest.mark.parametrize(
    ("token", "screen", "expected"),
    [
        ("*2", 4096, 8192),
        ("*2", 8192, 8192),
        ("9", 9999, 9999),
        ("oct", 4096, 4096),
    ],
)
def test_press_capped(token: str, screen: int, expected: int) -> None:
    """A press whose result passes the ceiling changes nothing."""
    assert press_capped(screen, parse_button(token), DISPLAY_MAX) == expected
