"""Print time of a deduced board."""

from collections.abc import Mapping

import deal

from days.day09.solution.constants import BASE_FACTOR, COL_WEIGHT, ROW_WEIGHT
from days.day09.solution.traces.shapes import Shape
from lib.grid import Point


def position_factor(cell: Point) -> int:
    """The multiplier of a cell's print time."""
    row, col = cell
    return BASE_FACTOR + ROW_WEIGHT * row + COL_WEIGHT * col


def is_not_negative(total: int) -> bool:
    """A print time total is never below zero."""
    return total >= 0


@deal.post(is_not_negative)
def total_print_time(shapes: Mapping[Point, Shape]) -> int:
    """Sum of print times weighted by position."""
    return sum(shape.print_time * position_factor(cell) for cell, shape in shapes.items())
