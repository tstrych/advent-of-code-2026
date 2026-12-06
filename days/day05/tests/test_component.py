"""Component tests: buttons and reach working together."""

from functools import reduce

import pytest

from days.day05.solution.buttons.parsing import parse_button
from days.day05.solution.buttons.pressing import press, press_capped
from days.day05.solution.constants import DISPLAY_MAX, PART1_PRESSES
from days.day05.solution.reach import reachable, reachable_capped

pytestmark = pytest.mark.component

EXAMPLE_TOKENS = ("9", "*9", "/2", "1->9", "oct", "bksp")
EXAMPLE_BUTTONS = tuple(parse_button(token) for token in EXAMPLE_TOKENS)
SEQUENCE_RESULT = 5


def test_pressing_in_token_order() -> None:
    """Nine, times nine, halved, replaced, octal, backspace ends on five."""
    assert reduce(press, EXAMPLE_BUTTONS, 0) == SEQUENCE_RESULT


def test_capped_pressing_agrees_without_overflow() -> None:
    """The same sequence under the cap gives the same screen."""
    shown = 0
    for button in EXAMPLE_BUTTONS:
        shown = press_capped(shown, button, DISPLAY_MAX)
    assert shown == SEQUENCE_RESULT


def test_three_press_values_fit_the_capped_set() -> None:
    """Every value within three presses is also reachable on the capped screen."""
    assert reachable(0, EXAMPLE_BUTTONS, PART1_PRESSES) <= reachable_capped(0, EXAMPLE_BUTTONS, DISPLAY_MAX)
