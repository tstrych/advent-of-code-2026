"""Tests for the trace shapes."""

import pytest

from days.day09.solution.traces.shapes import Shape, opposite_side, shape_with_sides
from lib.grid import Direction

pytestmark = pytest.mark.unit


def test_opposite_side_faces_back() -> None:
    """The neighbour sees the link from the other side."""
    assert opposite_side(Direction.NORTH) == Direction.SOUTH
    assert opposite_side(Direction.WEST) == Direction.EAST


def test_shape_sides_and_print_time() -> None:
    """Sides and times follow the shape."""
    north_west_time = 13
    assert Shape("F").sides == {Direction.SOUTH, Direction.EAST}
    assert Shape("J").print_time == north_west_time


def test_shape_with_sides_round_trips() -> None:
    """Every shape is found by its sides."""
    assert all(shape_with_sides(shape.sides) is shape for shape in Shape)


def test_shape_with_sides_rejects_one_side() -> None:
    """One side is no shape."""
    with pytest.raises(ValueError, match="NORTH"):
        shape_with_sides(frozenset((Direction.NORTH,)))
