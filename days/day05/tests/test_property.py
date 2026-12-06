"""Property tests of parsing, reachability and the capped press."""

import itertools
from functools import reduce

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day05.solution import solve
from days.day05.solution.buttons.model import Button
from days.day05.solution.buttons.parsing import parse_button
from days.day05.solution.buttons.pressing import press, press_capped
from days.day05.solution.reach import reachable, reachable_capped

pytestmark = pytest.mark.property

MAX_EXAMPLES = 50
MAX_SCREEN = 9999
MAX_CEILING = 999
MAX_PRESSES = 3
MAX_APPEND = 99

digits = st.integers(0, 9)
append_tokens = st.integers(0, MAX_APPEND).map(str)
multiply_tokens = digits.map("*{}".format)
divide_tokens = st.integers(1, 9).map("/{}".format)
replace_tokens = st.tuples(digits, digits).map("{0[0]}->{0[1]}".format)
symbolic_tokens = st.sampled_from(["oct", "bksp"])
tokens = st.one_of(append_tokens, multiply_tokens, divide_tokens, replace_tokens, symbolic_tokens)


def parse_all(texts: list[str]) -> tuple[Button, ...]:
    """Parse every token text into a button."""
    return tuple(parse_button(text) for text in texts)


button_sets = st.lists(tokens, min_size=1, max_size=4).map(parse_all)


def brute_force(buttons: tuple[Button, ...], presses: int) -> frozenset[int]:
    """Every value reached by pressing any sequence of at most `presses` buttons."""
    return frozenset(
        reduce(press, sequence, 0)
        for length in range(presses + 1)
        for sequence in itertools.product(buttons, repeat=length)
    )


@settings(max_examples=MAX_EXAMPLES)
@given(st.lists(tokens, max_size=6))
def test_parse_round_trip(texts: list[str]) -> None:
    """Bracketed tokens parse to the same buttons as parse_button gives."""
    line = " ".join(f"[{text}]" for text in texts)
    assert solve.parse(line) == tuple(parse_button(text) for text in texts)


@settings(max_examples=MAX_EXAMPLES)
@given(button_sets, st.integers(0, MAX_PRESSES))
def test_reachable_matches_brute_force(buttons: tuple[Button, ...], presses: int) -> None:
    """Layered search agrees with enumerating every press sequence."""
    assert reachable(0, buttons, presses) == brute_force(buttons, presses)


@settings(max_examples=MAX_EXAMPLES)
@given(button_sets, st.integers(0, MAX_PRESSES - 1))
def test_reachable_monotone_in_presses(buttons: tuple[Button, ...], presses: int) -> None:
    """One more press never loses a value."""
    assert reachable(0, buttons, presses) <= reachable(0, buttons, presses + 1)


@settings(max_examples=MAX_EXAMPLES)
@given(button_sets, st.integers(0, MAX_CEILING))
def test_capped_set_is_closed(buttons: tuple[Button, ...], ceiling: int) -> None:
    """The capped set holds zero, stays under the ceiling and is closed under presses."""
    screens = reachable_capped(0, buttons, ceiling)
    assert 0 in screens
    assert max(screens) <= ceiling
    assert all(press_capped(screen, button, ceiling) in screens for screen in screens for button in buttons)


@settings(max_examples=MAX_EXAMPLES)
@given(st.integers(0, MAX_SCREEN), tokens, st.integers(0, MAX_SCREEN))
def test_press_capped_range(screen: int, token: str, ceiling: int) -> None:
    """The capped press either stays put or lands within the ceiling, matching press."""
    button = parse_button(token)
    pressed = press_capped(screen, button, ceiling)
    assert pressed == screen or pressed <= ceiling
    if press(screen, button) <= ceiling:
        assert pressed == press(screen, button)


@settings(max_examples=MAX_EXAMPLES)
@given(button_sets)
def test_order_independence(buttons: tuple[Button, ...]) -> None:
    """Reversing the buttons changes neither part."""
    reversed_buttons = tuple(reversed(buttons))
    assert solve.part1(buttons) == solve.part1(reversed_buttons)
    assert solve.part2(buttons) == solve.part2(reversed_buttons)
