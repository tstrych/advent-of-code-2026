"""Unit tests of pressing a button, plain and capped."""

import pytest

from days.day05.solution.buttons.parsing import parse_button
from days.day05.solution.buttons.pressing import press, press_capped
from days.day05.solution.constants import DISPLAY_MAX
from days.day05.tests.unit.cases_press import CAPPED_TEXT, PRESS_TEXT
from days.day05.tests.unit.tables import table

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("row", table(PRESS_TEXT))
def test_press(row: tuple[str, ...]) -> None:
    """Pressing gives the value the puzzle text describes."""
    screen, token, expected = row
    assert press(int(screen), parse_button(token)) == int(expected)


@pytest.mark.parametrize("row", table(CAPPED_TEXT))
def test_press_capped(row: tuple[str, ...]) -> None:
    """A result above the ceiling is a no-op; one equal to it is kept."""
    screen, token, expected = row
    assert press_capped(int(screen), parse_button(token), DISPLAY_MAX) == int(expected)
