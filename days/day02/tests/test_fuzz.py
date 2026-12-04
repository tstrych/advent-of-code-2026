"""Fuzz tests: parse either succeeds or raises ValueError."""

from typing import Final

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day02.solution import solve
from days.day02.solution.colors import Color

pytestmark = pytest.mark.fuzz

EXAMPLES: Final = 50
MAX_LENGTH: Final = 30
STRIP_LETTERS: Final = "roygbv"
NOISY_ALPHABET: Final = f"{STRIP_LETTERS}x \n\t"


@settings(max_examples=EXAMPLES)
@given(st.text(max_size=MAX_LENGTH))
def test_arbitrary_text(text: str) -> None:
    """Only ValueError may escape parse."""
    try:
        puzzle = solve.parse(text)
    except ValueError:
        return
    assert isinstance(puzzle, tuple)
    assert all(isinstance(color, Color) for color in puzzle)


@settings(max_examples=EXAMPLES)
@given(st.text(alphabet=NOISY_ALPHABET, max_size=MAX_LENGTH))
def test_noisy_programs(text: str) -> None:
    """Valid letters parse and anything else is rejected."""
    stripped = text.strip()
    if set(stripped) <= set(STRIP_LETTERS):
        assert len(solve.parse(text)) == len(stripped)
    else:
        with pytest.raises(ValueError, match="unknown colour letter"):
            solve.parse(text)
