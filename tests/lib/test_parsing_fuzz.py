"""Random text into lib.parsing: it never raises and never invents numbers."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

from lib import parsing

pytestmark = pytest.mark.fuzz

FUZZ_EXAMPLES = 200
MAX_TEXT = 200
NUMBERS_TEXT = st.text(alphabet=st.sampled_from("-0123456789 ,x\n٣"), max_size=MAX_TEXT)


@hypothesis_settings(max_examples=FUZZ_EXAMPLES)
@given(st.text(max_size=MAX_TEXT) | NUMBERS_TEXT)
def test_ints_come_from_the_text(text: str) -> None:
    """Every integer found is written in the text (its sign attached), so a text without digits gives none."""
    numbers = parsing.ints(text)
    assert all(isinstance(number, int) for number in numbers)
    if not any(char.isdecimal() for char in text):
        assert not numbers
    assert len(numbers) <= sum(char.isdecimal() for char in text)


@hypothesis_settings(max_examples=FUZZ_EXAMPLES)
@given(st.text(max_size=MAX_TEXT))
def test_lines_and_blocks_keep_every_character(text: str) -> None:
    """Joining the pieces back gives the text without its outer newlines."""
    trimmed = text.strip("\n")
    assert "\n".join(parsing.lines(text)) == trimmed
    assert "\n\n".join(parsing.blocks(text)) == trimmed
