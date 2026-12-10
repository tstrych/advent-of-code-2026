"""Arbitrary input only fails with ValueError."""

from contextlib import suppress

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day09.solution import solve
from days.day09.solution.traces.board import Board

pytestmark = pytest.mark.fuzz

TILE_CHARS = "#.|-F7LJ"
FUZZ_EXAMPLES = 50
SOUP_SIZE = 40
TEXT_SIZE = 30
BOARD_SIDE = 3
SIDES = st.integers(1, BOARD_SIDE)


@st.composite
def small_boards(draw: st.DrawFn) -> str:
    """Equal-width rows of tiles, at most 3x3."""
    height = draw(SIDES)
    width = draw(SIDES)
    row = st.text(alphabet=TILE_CHARS, min_size=width, max_size=width)
    return "\n".join(draw(st.lists(row, min_size=height, max_size=height)))


def _parses_or_rejects(text: str) -> None:
    with suppress(ValueError):
        assert isinstance(solve.parse(text), Board)


@settings(max_examples=FUZZ_EXAMPLES, deadline=None)
@given(st.text(alphabet=f"{TILE_CHARS}\nx ", max_size=SOUP_SIZE))
def test_parse_tile_soup(text: str) -> None:
    """Near-valid text parses or raises ValueError."""
    _parses_or_rejects(text)


@settings(max_examples=FUZZ_EXAMPLES, deadline=None)
@given(st.text(max_size=TEXT_SIZE))
def test_parse_any_text(text: str) -> None:
    """Any unicode parses or raises ValueError."""
    _parses_or_rejects(text)


@settings(max_examples=FUZZ_EXAMPLES, deadline=None)
@given(small_boards())
def test_parts_on_small_boards(text: str) -> None:
    """Each part returns a non-negative total or raises ValueError."""
    board = solve.parse(text)
    for solver in (solve.part1, solve.part2):
        with suppress(ValueError):
            assert int(solver(board)) >= 0
