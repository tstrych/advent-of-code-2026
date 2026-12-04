"""Tree positions and axis-aligned square counting."""

from collections.abc import Sequence
from itertools import combinations

from days.day03.solution.constants import TREE
from lib.grid import Point, grid, grid_find

type Trees = frozenset[Point]


def tree_positions(text: str) -> Trees:
    """Positions of every tree in the map."""
    cells, _, _ = grid(text)
    return frozenset(grid_find(cells, TREE))


def rows_of(trees: Trees) -> dict[int, tuple[int, ...]]:
    """Map each row to its tree columns in ascending order."""
    columns_by_row: dict[int, list[int]] = {}
    for row, col in sorted(trees):
        columns_by_row.setdefault(row, []).append(col)
    return {top: tuple(cols) for top, cols in columns_by_row.items()}


def squares_with_top_edge(trees: Trees, row: int, cols: Sequence[int]) -> int:
    """Count squares whose top edge lies in `row`, given its sorted tree columns."""
    top_edges = combinations(cols, 2)
    return sum(1 for left, right in top_edges if _has_bottom_edge(trees, row, left, right))


def count_squares(trees: Trees) -> int:
    """Count axis-aligned squares with a tree on all four corners."""
    per_row = (squares_with_top_edge(trees, row, cols) for row, cols in rows_of(trees).items())
    return sum(per_row)


def _has_bottom_edge(trees: Trees, row: int, left: int, right: int) -> bool:
    """Whether both bottom corners of the square on this top edge are trees."""
    bottom = row + right - left
    return (bottom, left) in trees and (bottom, right) in trees
