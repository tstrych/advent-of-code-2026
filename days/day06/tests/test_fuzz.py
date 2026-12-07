"""Fuzz tests: parse raises ValueError or returns a Manual."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day06.solution import solve
from days.day06.solution.panel.placement import Manual

pytestmark = pytest.mark.fuzz

EXAMPLES = 50
SHORT_TEXT = 40
MANUAL_TEXT = st.text(alphabet="0123456789-,@?\n ", max_size=60)
ANY_TEXT = st.text(max_size=SHORT_TEXT)
HEADS = st.lists(st.integers(0, EXAMPLES), min_size=1, max_size=6)
GAPS = st.integers(0, 3)


def assert_parses_or_rejects(text: str) -> None:
    """Only ValueError may escape the parser."""
    try:
        puzzle = solve.parse(text)
    except ValueError:
        return
    assert isinstance(puzzle, Manual)


def wiring_line(head: int) -> str:
    """A line wiring `head` to the next two numbers."""
    targets = ",".join((str(head + 1), str(head + 2)))
    return "-".join((str(head), targets))


@settings(max_examples=EXAMPLES)
@given(MANUAL_TEXT)
def test_manual_shaped_text(text: str) -> None:
    """Text over the manual's alphabet."""
    assert_parses_or_rejects(text)


@settings(max_examples=EXAMPLES)
@given(ANY_TEXT)
def test_any_unicode(text: str) -> None:
    """Arbitrary text."""
    assert_parses_or_rejects(text)


@settings(max_examples=EXAMPLES)
@given(HEADS, GAPS)
def test_wiring_lines_with_blank_gaps(heads: list[int], gap: int) -> None:
    """Wiring lines separated by blank lines."""
    separator = "\n" * (gap + 1)
    assert_parses_or_rejects(separator.join(wiring_line(head) for head in heads))
