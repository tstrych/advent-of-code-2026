"""Tests for the trace shapes: sides, print times and lookup by sides."""

import pytest

from days.day09.solution.traces.shapes import Shape, opposite_side, shape_with_sides
from lib.grid import Direction

pytestmark = pytest.mark.unit

PRINT_TIMES = (2, 3, 5, 7, 11, 13)
THREE_SIDES = (Direction.NORTH, Direction.EAST, Direction.SOUTH)


def test_opposite_side_faces_back() -> None:
    """The neighbour sees the link from the other side."""
    assert opposite_side(Direction.NORTH) == Direction.SOUTH
    assert opposite_side(Direction.WEST) == Direction.EAST


def test_shape_sides_and_print_time() -> None:
    """Sides and times follow the shape."""
    north_west_time = 13
    assert Shape("F").sides == {Direction.SOUTH, Direction.EAST}
    assert Shape("J").print_time == north_west_time


def test_shape_sides() -> None:
    """Representative shapes connect the expected sides."""
    assert Shape("F").sides == frozenset((Direction.SOUTH, Direction.EAST))
    assert Shape("|").sides == {Direction.NORTH, Direction.SOUTH}
    assert Shape("J").sides == {Direction.NORTH, Direction.WEST}


def test_print_times_follow_enum_order() -> None:
    """Base print times are the first six primes."""
    assert tuple(shape.print_time for shape in Shape) == PRINT_TIMES


@pytest.mark.parametrize("shape", list(Shape))
def test_sides_round_trip(shape: Shape) -> None:
    """Looking a shape up by its sides returns it."""
    assert shape_with_sides(shape.sides) is shape


def test_one_side_is_rejected() -> None:
    """A single side has no shape."""
    sides = frozenset((Direction.NORTH,))
    with pytest.raises(ValueError, match=r"expected the two sides of a shape, got \['NORTH'\]"):
        shape_with_sides(sides)


def test_three_sides_are_rejected() -> None:
    """Three sides have no shape."""
    sides = frozenset(THREE_SIDES)
    with pytest.raises(ValueError, match="two sides of a shape"):
        shape_with_sides(sides)
