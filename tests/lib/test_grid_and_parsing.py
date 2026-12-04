"""Unit and property tests for lib/: parsing, grids, intervals, process map (search lives in test_lib_search)."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise, product

import pytest
from hypothesis import given
from hypothesis import strategies as st

from lib import grid, parallel, parsing, sequences

MAZE = "#.S\n..#\nE.."
MAZE_SIDE = 3
RING_CENTRE = (2, 5)
MAX_COORDINATE = 40
MAX_SPAN = 6
PMAP_INPUTS = 9
PMAP_CHUNK = 2
CHAINED = (
    (5, 8),
    (1, 3),
    (4, 4),
    (9, 10),
    (10, 10),
)


def square(number: int) -> int:
    """Top-level, so process-pool workers can unpickle it."""
    return number * number


def covered(intervals: Sequence[sequences.Interval]) -> set[int]:
    """Every integer inside the inclusive intervals."""
    return {number for low, high in intervals for number in range(low, high + 1)}


def ring(point: grid.Point) -> set[grid.Point]:
    """The 3x3 square around a point, without the point."""
    row, col = point
    rows = range(row - 1, row + 2)
    cols = range(col - 1, col + 2)
    return set(product(rows, cols)) - {point}


def span_interval(start_and_span: tuple[int, int]) -> sequences.Interval:
    """(start, span) -> the inclusive interval [start, start + span]."""
    start, span = start_and_span
    return start, start + span


interval_lists = st.lists(
    st.tuples(st.integers(0, MAX_COORDINATE), st.integers(0, MAX_SPAN)).map(span_interval),
)


@pytest.mark.unit
class TestParsing:
    """ints, lines, blocks, strip_tags, strip_elements."""

    def test_ints_finds_signed_numbers(self) -> None:
        """Negative signs belong to the number, other text is ignored."""
        assert parsing.ints("x=-3, y=10 z7") == [-3, 10, 7]

    def test_ints_without_numbers(self) -> None:
        """No digits, no numbers."""
        assert not parsing.ints("none here")

    def test_lines_strips_outer_newlines_only(self) -> None:
        """Leading and trailing newlines go, inner blank lines stay."""
        assert parsing.lines("\nab\n\ncd\n\n") == ["ab", "", "cd"]

    def test_blocks_split_on_blank_lines(self) -> None:
        """Each block keeps its own newlines."""
        assert parsing.blocks("a\nb\n\nc\n") == ["a\nb", "c"]

    def test_strip_tags_keeps_text_and_stray_brackets(self) -> None:
        """Every tag goes; a lone `<` or `>` and an empty `<>` are text."""
        assert parsing.strip_tags('<p>a <em class="x">b</em> 1 < 2 <> 3</p>') == "a b 1 < 2 <> 3"

    def test_strip_tags_by_name_prefix(self) -> None:
        """Only tags whose name starts with the prefix go, each replaced by the replacement."""
        stripped = parsing.strip_tags("<command-name>/day</command-name><b>", name_prefix="command-", replacement=" ")
        assert stripped == " /day <b>"

    def test_strip_elements_drops_content(self) -> None:
        """The named element goes with everything inside it, across lines."""
        assert parsing.strip_elements("a<x>b\nc</x>d<x>e</x>", "x", replacement=" ") == "a d "


@pytest.mark.unit
class TestGrid:
    """grid, grid_find, Direction, neighbors4, neighbors8."""

    def test_grid_size_and_cells(self) -> None:
        """Every character lands at (row, col)."""
        cells, height, width = grid.grid(MAZE)
        assert (height, width) == (MAZE_SIDE, MAZE_SIDE)
        assert len(cells) == MAZE_SIDE * MAZE_SIDE
        assert cells[0, 2] == "S"

    def test_grid_find(self) -> None:
        """All positions of a character, in reading order; none when absent."""
        cells, _, _ = grid.grid(MAZE)
        assert grid.grid_find(cells, "#") == [(0, 0), (1, 2)]
        assert not grid.grid_find(cells, "?")

    def test_neighbors4_clockwise_from_north(self) -> None:
        """N E S W, no bounds check."""
        origin = (0, 0)
        offsets = [direction.offset for direction in grid.Direction.orthogonal()]
        assert grid.neighbors4(origin) == offsets
        direction = grid.Direction
        assert direction.orthogonal() == (direction.NORTH, direction.EAST, direction.SOUTH, direction.WEST)
        assert direction.NORTH.offset == (-1, 0)

    def test_direction_step_scales_the_offset(self) -> None:
        """A step of several cells moves that many offsets; diagonals follow the orthogonal four."""
        assert grid.Direction.SOUTH_WEST.step(RING_CENTRE, 2) == (4, 3)
        assert grid.Direction.with_diagonals()[:4] == grid.Direction.orthogonal()

    def test_neighbors8_ring_around_the_point(self) -> None:
        """The 4 orthogonal neighbours first, then the diagonals."""
        neighbours = grid.neighbors8(RING_CENTRE)
        orthogonal = grid.neighbors4(RING_CENTRE)
        assert len(neighbours) == len(ring(RING_CENTRE))
        assert set(neighbours) == ring(RING_CENTRE)
        assert neighbours[: len(orthogonal)] == orthogonal


@pytest.mark.unit
class TestMergeIntervals:
    """Inclusive interval union."""

    def test_overlapping_and_touching_merge(self) -> None:
        """(1, 3) + (4, 4) touch, (9, 10) swallows (10, 10)."""
        assert sequences.merge_intervals(CHAINED) == [(1, 10)]

    def test_gaps_stay_separate(self) -> None:
        """A gap of one integer keeps intervals apart."""
        separate = [(1, 4), (6, 7)]
        assert sequences.merge_intervals(reversed(separate)) == separate

    def test_empty(self) -> None:
        """Nothing in, nothing out."""
        assert not sequences.merge_intervals([])


@pytest.mark.property
class TestMergeIntervalsProperties:
    """Invariants of the union over generated interval lists."""

    @given(interval_lists)
    def test_sorted_disjoint_and_same_cover(self, intervals: list[sequences.Interval]) -> None:
        """Output is sorted, separated by a gap, and covers exactly the input's integers."""
        merged = sequences.merge_intervals(intervals)
        assert all(low <= high for low, high in merged)
        gaps = [right[0] - left[1] for left, right in pairwise(merged)]
        assert all(gap > 1 for gap in gaps)
        assert covered(merged) == covered(intervals)


@pytest.mark.unit
class TestPmap:
    """Process-parallel map."""

    def test_keeps_input_order(self) -> None:
        """Same answers as the built-in map, in input order."""
        numbers = range(PMAP_INPUTS)
        assert parallel.pmap(square, numbers) == list(map(square, numbers))

    def test_explicit_chunksize(self) -> None:
        """A chunk size changes the batching, not the answers."""
        numbers = range(PMAP_INPUTS)
        assert parallel.pmap_chunked(square, numbers, PMAP_CHUNK) == list(map(square, numbers))
