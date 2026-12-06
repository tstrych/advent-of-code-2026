"""Fuzz tests of parsing."""

import contextlib

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day05.solution import solve
from days.day05.solution.buttons.pressing import press

pytestmark = pytest.mark.fuzz

MAX_EXAMPLES = 50
MAX_LENGTH = 40
NEAR_VALID_ALPHABET = "[]0123456789*/->octbksp \n"


def assert_parses_or_rejects(text: str) -> None:
    """Parsing returns a tuple of buttons that can all be pressed, or raises a ValueError, nothing else."""
    with contextlib.suppress(ValueError):
        puzzle = solve.parse(text)
        assert isinstance(puzzle, tuple)
        assert all(press(1, button) >= 0 for button in puzzle)


@settings(max_examples=MAX_EXAMPLES)
@given(st.text(max_size=MAX_LENGTH))
def test_parse_arbitrary_text(text: str) -> None:
    """Arbitrary text parses or raises a ValueError."""
    assert_parses_or_rejects(text)


@settings(max_examples=MAX_EXAMPLES)
@given(st.text(alphabet=NEAR_VALID_ALPHABET, max_size=MAX_LENGTH))
def test_parse_near_valid_text(text: str) -> None:
    """Text drawn from the button alphabet parses or raises a ValueError."""
    assert_parses_or_rejects(text)
