"""Fuzz tests of parsing and part 1."""

import contextlib

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day04.solution import solve

pytestmark = pytest.mark.fuzz

MAX_EXAMPLES = 50


@settings(max_examples=MAX_EXAMPLES)
@given(st.text(max_size=60))
def test_parse_accepts_any_text(text: str) -> None:
    """Parsing never fails and returns newline free strings."""
    puzzle = solve.parse(text)
    assert isinstance(puzzle, list)
    assert all(isinstance(line, str) and "\n" not in line for line in puzzle)


@settings(max_examples=MAX_EXAMPLES)
@given(st.text(alphabet="roygbv?\n", max_size=60))
def test_part1_answers_or_rejects(text: str) -> None:
    """Part 1 gives a non negative integer or a ValueError."""
    with contextlib.suppress(ValueError):
        answer = solve.part1(solve.parse(text))
        assert isinstance(answer, int)
        assert answer >= 0
