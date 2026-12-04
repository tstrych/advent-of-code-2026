"""Unit tests for the square counting helpers."""

import random
from typing import Final

import pytest

from days.day03.solution.constants import (
    GEN_MAX_SIZE,
    GEN_MIN_SIZE,
    GROUND,
    TREE,
)
from days.day03.solution.rotated import (
    count_by_corner_and_side,
    count_rotated_squares,
    quarter_turn,
    random_map,
    squares_on_edge,
)
from days.day03.solution.squares import (
    count_squares,
    rows_of,
    squares_with_top_edge,
    tree_positions,
)
from lib.grid import Point

pytestmark = pytest.mark.unit

SIDE: Final = range(3)
BLOCK_TREES: Final = frozenset((row, col) for row in SIDE for col in SIDE)
DIAMOND_CORNERS: Final = ((0, 1), (1, 0), (1, 2), (2, 1))
DIAMOND_TREES: Final = frozenset(DIAMOND_CORNERS)
ELL_TREES: Final = frozenset(((0, 0), (0, 1), (1, 0)))
SEEDS: Final = 5
FIXED_SEED: Final = 7
BLOCK_AXIS: Final = 5
BLOCK_ANY: Final = 6
DIAGONAL_TREES: Final = frozenset(((0, 0), (1, 1)))
SCATTERED_POINTS: Final = ((0, 1), (0, 4), (2, 0), (2, 3))
SCATTERED_TREES: Final = frozenset(SCATTERED_POINTS)


class TestAxisSquares:
    """Parsing, grouping and axis-aligned counting."""

    @pytest.mark.parametrize(
        ("text", "trees"),
        [
            ("#.\n.#\n", DIAGONAL_TREES),
            ("..\n..\n", frozenset()),
            ("", frozenset()),
        ],
    )
    def test_tree_positions(self, text: str, trees: frozenset[Point]) -> None:
        """Only tree cells are collected, and empty text is fine."""
        assert tree_positions(text) == trees

    def test_rows_of_sorts_columns(self) -> None:
        """Columns are grouped by row in ascending order."""
        assert rows_of(SCATTERED_TREES) == {0: (1, 4), 2: (0, 3)}

    def test_rows_of_empty(self) -> None:
        """No trees means no rows."""
        assert rows_of(frozenset()) == {}

    @pytest.mark.parametrize(
        ("row", "cols", "count"),
        [
            (0, (0, 1, 2), 3),
            (2, (0, 1, 2), 0),
            (0, (1,), 0),
        ],
    )
    def test_squares_with_top_edge(
        self,
        row: int,
        cols: tuple[int, ...],
        count: int,
    ) -> None:
        """Top edges count only when both bottom corners are trees."""
        assert squares_with_top_edge(BLOCK_TREES, row, cols) == count

    def test_count_squares_empty(self) -> None:
        """An empty map holds no squares."""
        assert count_squares(frozenset()) == 0

    def test_count_squares_axis_only(self) -> None:
        """Tilted squares are not counted."""
        assert count_squares(BLOCK_TREES) == BLOCK_AXIS
        assert count_squares(DIAMOND_TREES) == 0


class TestRotatedSquares:
    """Any-rotation counting and the brute reference."""

    @pytest.mark.parametrize(
        ("offset", "turned"),
        [
            ((1, 0), (0, -1)),
            ((2, 3), (3, -2)),
            ((0, 0), (0, 0)),
        ],
    )
    def test_quarter_turn(
        self,
        offset: tuple[int, int],
        turned: tuple[int, int],
    ) -> None:
        """Offsets rotate by ninety degrees."""
        assert quarter_turn(offset) == turned

    @pytest.mark.parametrize(
        ("trees", "edge", "count"),
        [
            (BLOCK_TREES, ((1, 0), (1, 1)), 2),
            (BLOCK_TREES, ((0, 0), (0, 1)), 1),
            (ELL_TREES, ((0, 0), (0, 1)), 0),
            (DIAMOND_TREES, ((0, 1), (1, 2)), 1),
        ],
    )
    def test_squares_on_edge(
        self,
        trees: frozenset[Point],
        edge: tuple[Point, Point],
        count: int,
    ) -> None:
        """Each side of an edge is checked for the far corners."""
        assert squares_on_edge(trees, *edge) == count

    def test_count_rotated_empty(self) -> None:
        """An empty map holds no squares."""
        assert count_rotated_squares(frozenset()) == 0

    def test_count_rotated(self) -> None:
        """Tilted and axis squares are both counted once."""
        assert count_rotated_squares(DIAMOND_TREES) == 1
        assert count_rotated_squares(BLOCK_TREES) == BLOCK_ANY

    def test_brute_empty(self) -> None:
        """The reference handles a map without trees."""
        assert count_by_corner_and_side(frozenset()) == 0

    def test_brute_counts(self) -> None:
        """The reference counts each square once."""
        assert count_by_corner_and_side(DIAMOND_TREES) == 1
        assert count_by_corner_and_side(BLOCK_TREES) == BLOCK_ANY


class TestRandomMap:
    """The input generator."""

    @pytest.mark.parametrize("seed", range(SEEDS))
    def test_shape(self, seed: int) -> None:
        """Generated maps are small squares of trees and ground."""
        text = random_map(random.Random(seed))
        assert text.endswith("\n")
        lines = text.splitlines()
        assert GEN_MIN_SIZE <= len(lines) <= GEN_MAX_SIZE
        widths = {len(line) for line in lines}
        assert widths == {len(lines)}
        assert set(text) <= {TREE, GROUND, "\n"}

    def test_is_deterministic(self) -> None:
        """The same seed gives the same map."""
        first = random_map(random.Random(FIXED_SEED))
        assert first == random_map(random.Random(FIXED_SEED))
