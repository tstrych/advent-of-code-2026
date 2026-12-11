"""Fuzz tests: arbitrary text never causes undocumented errors."""

from collections.abc import Callable

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day10.solution import solve
from days.day10.solution.broadcast.maze import MazeShapeError
from days.day10.solution.broadcast.search import NoBroadcastError
from days.day10.solution.matching import NoMatchingError
from days.day10.solution.region import Region
from lib.answer import Answer

pytestmark = pytest.mark.fuzz

EXAMPLES = 50
GRID_TEXT_SIZE = 40
ANY_TEXT_SIZE = 30


@st.composite
def small_grids(draw: st.DrawFn) -> str:
    """A grid of at most 3 by 4 region characters."""
    height = draw(st.integers(1, 3))
    width = draw(st.integers(1, 4))
    row = st.text(alphabet="#.@S", min_size=width, max_size=width)
    return "\n".join(draw(st.lists(row, min_size=height, max_size=height)))


def _assert_regions(text: str) -> None:
    puzzle = solve.parse(text)
    assert isinstance(puzzle, tuple)
    assert all(isinstance(region, Region) for region in puzzle)


def _assert_contract(
    solver: Callable[[solve.Puzzle], Answer],
    puzzle: solve.Puzzle,
    documented: tuple[type[ValueError], ...],
) -> None:
    try:
        answer = solver(puzzle)
    except documented:
        return
    assert isinstance(answer, int)
    assert answer >= 0


@settings(max_examples=EXAMPLES, deadline=None)
@given(st.text(alphabet="#.@S\nx ", max_size=GRID_TEXT_SIZE))
def test_parse_grid_like_text(text: str) -> None:
    """Parse accepts grid-like text."""
    _assert_regions(text)


@settings(max_examples=EXAMPLES, deadline=None)
@given(st.text(max_size=ANY_TEXT_SIZE))
def test_parse_any_text(text: str) -> None:
    """Parse accepts any unicode."""
    _assert_regions(text)


@settings(max_examples=EXAMPLES, deadline=None)
@given(small_grids())
def test_parts_on_small_grids(text: str) -> None:
    """Parts answer or raise their documented errors."""
    puzzle = solve.parse(text)
    _assert_contract(solve.part1, puzzle, (NoMatchingError,))
    _assert_contract(solve.part2, puzzle, (MazeShapeError, NoBroadcastError))
