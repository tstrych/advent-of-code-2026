"""Tests for tree parsing and axis-aligned square counting."""

from itertools import product

import pytest

from days.day03.solution.squares import (
    count_squares,
    rows_of,
    squares_with_top_edge,
    tree_positions,
)

pytestmark = pytest.mark.unit


def test_tree_positions_keeps_only_trees() -> None:
    """Only `#` cells become positions."""
    assert tree_positions("#.\n.#\n") == frozenset(((0, 0), (1, 1)))


def test_rows_of_sorts_columns() -> None:
    """Columns are grouped by row in ascending order."""
    trees = frozenset(((1, 3), (0, 2), (1, 0)))
    assert rows_of(trees) == {0: (2,), 1: (0, 3)}


@pytest.mark.parametrize(
    ("missing", "expected"),
    [((), 1), (((1, 1),), 0)],
)
def test_top_edge_needs_bottom_corners(missing: tuple[tuple[int, int], ...], expected: int) -> None:
    """A pair counts only when both corners below exist."""
    trees = frozenset(product(range(2), range(2))).difference(missing)
    assert squares_with_top_edge(trees, 0, (0, 1)) == expected


@pytest.mark.parametrize(("size", "expected"), [(5, 30)])
def test_count_squares_full_grid(size: int, expected: int) -> None:
    """A full 5x5 grid holds 16+9+4+1 squares."""
    trees = frozenset(product(range(size), range(size)))
    assert count_squares(trees) == expected


def test_count_squares_single_tree_rows() -> None:
    """Rows with fewer than two trees contribute nothing."""
    assert count_squares(frozenset(((0, 0), (1, 1)))) == 0
