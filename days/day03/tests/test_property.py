"""Property tests for the square counters."""

from typing import Final

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day03.solution import solve
from days.day03.solution.constants import GROUND, TREE
from days.day03.solution.rotated import (
    count_by_corner_and_side,
    count_rotated_squares,
    quarter_turn,
)
from days.day03.solution.squares import Trees, count_squares

pytestmark = pytest.mark.property

EXAMPLES: Final = 50
MAX_COORDINATE: Final = 5
MAX_TREES: Final = 20
MAX_SHIFT: Final = 10
MAX_OFFSET: Final = 100

coordinates = st.integers(0, MAX_COORDINATE)
points = st.tuples(coordinates, coordinates)
tree_sets = st.frozensets(points, max_size=MAX_TREES)
shifts = st.integers(0, MAX_SHIFT)
offsets = st.integers(-MAX_OFFSET, MAX_OFFSET)


def both_counts(trees: Trees) -> tuple[int, int]:
    """Axis-aligned and any-rotation counts."""
    return count_squares(trees), count_rotated_squares(trees)


def render_row(trees: Trees, row: int, width: int) -> str:
    """Draw one line of the map."""
    cells = (TREE if (row, col) in trees else GROUND for col in range(width))
    return "".join(cells)


def render(trees: Trees) -> str:
    """Draw the trees as puzzle text."""
    height = 1 + max(row for row, _ in trees)
    width = 1 + max(col for _, col in trees)
    drawn = (render_row(trees, row, width) for row in range(height))
    return "".join(f"{line}\n" for line in drawn)


@settings(max_examples=EXAMPLES)
@given(tree_sets)
def test_matches_brute_force(trees: Trees) -> None:
    """Both counting methods agree."""
    assert count_rotated_squares(trees) == count_by_corner_and_side(trees)


@settings(max_examples=EXAMPLES)
@given(tree_sets)
def test_axis_squares_are_a_subset(trees: Trees) -> None:
    """Allowing rotation never loses squares."""
    assert count_rotated_squares(trees) >= count_squares(trees)


@settings(max_examples=EXAMPLES)
@given(tree_sets, shifts, shifts)
def test_translation_invariance(trees: Trees, d_row: int, d_col: int) -> None:
    """Moving the whole forest keeps the counts."""
    moved = frozenset((row + d_row, col + d_col) for row, col in trees)
    assert both_counts(moved) == both_counts(trees)


@settings(max_examples=EXAMPLES)
@given(tree_sets)
def test_transpose_invariance(trees: Trees) -> None:
    """Mirroring on the diagonal keeps the counts."""
    mirrored = frozenset((col, row) for row, col in trees)
    assert both_counts(mirrored) == both_counts(trees)


@settings(max_examples=EXAMPLES)
@given(tree_sets, points)
def test_adding_a_tree_never_loses(
    trees: Trees,
    extra: tuple[int, int],
) -> None:
    """Counts are monotone in the tree set."""
    axis, rotated = both_counts(trees)
    more_axis, more_rotated = both_counts(trees | {extra})
    assert more_axis >= axis
    assert more_rotated >= rotated


@settings(max_examples=EXAMPLES)
@given(st.tuples(offsets, offsets))
def test_quarter_turn_identities(offset: tuple[int, int]) -> None:
    """Two turns negate and four turns restore."""
    half = quarter_turn(quarter_turn(offset))
    d_row, d_col = offset
    assert half == (-d_row, -d_col)
    assert quarter_turn(quarter_turn(half)) == offset


@settings(max_examples=EXAMPLES)
@given(st.frozensets(points, min_size=1, max_size=MAX_TREES))
def test_render_round_trip(trees: Trees) -> None:
    """Parsing a drawn map gives the same trees."""
    assert solve.parse(render(trees)) == trees
