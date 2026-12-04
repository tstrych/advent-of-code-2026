"""Fuzz tests for day 01."""

import contextlib

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day01.solution import solve
from days.day01.solution.constants import PICK_COUNT

pytestmark = pytest.mark.fuzz

EXAMPLES = 50
MAX_TEXT = 40
MAX_ID = 999
MAX_LINES = 10


@settings(max_examples=EXAMPLES)
@given(st.text(max_size=MAX_TEXT))
def test_parse_arbitrary_text(text: str) -> None:
    """Any text either parses to ints or raises ValueError."""
    with contextlib.suppress(ValueError):
        parsed = solve.parse(text)
        assert isinstance(parsed, tuple)
        assert all(isinstance(id_value, int) for id_value in parsed)


@settings(max_examples=EXAMPLES)
@given(st.lists(st.integers(1, MAX_ID), max_size=MAX_LINES))
def test_parts_raise_only_when_too_few(ids: list[int]) -> None:
    """ValueError is raised exactly when fewer than three IDs differ."""
    text = "\n".join(map(str, ids))
    for solver in (solve.part1, solve.part2):
        if len(set(ids)) < PICK_COUNT:
            with pytest.raises(ValueError, match=r"invalid literal|distinct"):
                solver(solve.parse(text))
        else:
            assert isinstance(solver(solve.parse(text)), int)
