"""Tests for square counting at any rotation."""

import random
from itertools import product

import pytest

from days.day03.solution.rotated import (
    count_by_corner_and_side,
    count_rotated_squares,
    quarter_turn,
    random_map,
    squares_on_edge,
)
from days.day03.solution.squares import tree_positions

pytestmark = pytest.mark.unit


def test_quarter_turn_rotates_offset() -> None:
    """The offset is turned by 90 degrees."""
    assert quarter_turn((1, 2)) == (2, -1)


@pytest.mark.parametrize(("size", "expected"), [(2, 1), (3, 2)])
def test_squares_on_edge_counts_both_sides(size: int, expected: int) -> None:
    """A middle edge has a square on each side, a border edge only one."""
    trees = frozenset(product(range(2), range(size)))
    assert squares_on_edge(trees, (0, size // 2), (1, size // 2)) == expected


@pytest.mark.parametrize(("size", "expected"), [(5, 50), (7, 196)])
def test_both_counts_on_full_grids(size: int, expected: int) -> None:
    """Fast and brute counts agree with the known totals."""
    trees = frozenset(product(range(size), range(size)))
    assert count_rotated_squares(trees) == expected
    assert count_by_corner_and_side(trees) == expected


def test_empty_set_has_no_squares() -> None:
    """No trees means no squares."""
    assert count_rotated_squares(frozenset()) == 0
    assert count_by_corner_and_side(frozenset()) == 0


def test_random_map_is_square_and_parsable() -> None:
    """Generated maps are square grids of trees and ground."""
    text = random_map(random.Random(1))
    rows = text.splitlines()
    assert text.endswith("\n")
    assert all(len(row) == len(rows) for row in rows)
    assert len(tree_positions(text)) == text.count("#")
