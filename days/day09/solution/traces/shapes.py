"""The six trace shapes."""

from enum import Enum

from lib.grid import Direction, negated


def opposite_side(side: Direction) -> Direction:
    """The side the neighbour on `side` faces back with."""
    return Direction(negated(side.offset))


class Shape(Enum):
    """A trace kind, valued by its character."""

    VERTICAL = "|"
    HORIZONTAL = "-"
    SOUTH_EAST = "F"
    SOUTH_WEST = "7"
    NORTH_EAST = "L"
    NORTH_WEST = "J"

    @property
    def sides(self) -> frozenset[Direction]:
        """The two sides this shape connects through."""
        by_shape = {
            Shape.VERTICAL: (Direction.NORTH, Direction.SOUTH),
            Shape.HORIZONTAL: (Direction.EAST, Direction.WEST),
            Shape.SOUTH_EAST: (Direction.SOUTH, Direction.EAST),
            Shape.SOUTH_WEST: (Direction.SOUTH, Direction.WEST),
            Shape.NORTH_EAST: (Direction.NORTH, Direction.EAST),
            Shape.NORTH_WEST: (Direction.NORTH, Direction.WEST),
        }
        return frozenset(by_shape[self])

    @property
    def print_time(self) -> int:
        """Base print time of this shape."""
        by_shape = {
            Shape.VERTICAL: 2,
            Shape.HORIZONTAL: 3,
            Shape.SOUTH_EAST: 5,
            Shape.SOUTH_WEST: 7,
            Shape.NORTH_EAST: 11,
            Shape.NORTH_WEST: 13,
        }
        return by_shape[self]


def shape_with_sides(sides: frozenset[Direction]) -> Shape:
    """The shape connecting exactly `sides`; ValueError if there is none."""
    for shape in Shape:
        if shape.sides == sides:
            return shape
    raise ValueError(f"expected the two sides of a shape, got {sorted(side.name for side in sides)}")
