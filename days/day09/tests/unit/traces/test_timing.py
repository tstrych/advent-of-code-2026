"""Tests for the print time."""

import pytest

from days.day09.solution.traces.shapes import Shape
from days.day09.solution.traces.timing import position_factor, total_print_time

pytestmark = pytest.mark.unit

FACTOR_CASES = (
    ((0, 0), 1),
    ((2, 3), 3003),
    ((5, 0), 6),
)
HORIZONTAL_TOTAL = 3003
NORTH_WEST_TOTAL = 26


@pytest.mark.parametrize(("cell", "factor"), FACTOR_CASES)
def test_position_factor(cell: tuple[int, int], factor: int) -> None:
    """The factor grows with row and column: columns weigh a thousand, rows one."""
    assert position_factor(cell) == factor


def test_total_print_time() -> None:
    """Each shape is weighted by its position."""
    assert total_print_time({}) == 0
    assert total_print_time({(0, 1): Shape.HORIZONTAL}) == HORIZONTAL_TOTAL
    assert total_print_time({(1, 0): Shape.NORTH_WEST}) == NORTH_WEST_TOTAL


def test_total_print_time_sums_cells() -> None:
    """Weighted sum over cells."""
    assert total_print_time({(0, 0): Shape.VERTICAL, (1, 0): Shape.HORIZONTAL}) == 8
