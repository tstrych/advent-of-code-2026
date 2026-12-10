"""Tests for print timing."""

import pytest

from days.day09.solution.traces.shapes import Shape
from days.day09.solution.traces.timing import position_factor, total_print_time

pytestmark = pytest.mark.unit


def test_position_factor_weighs_columns() -> None:
    """Columns weigh a thousand, rows one."""
    expected_factor = 3003
    assert position_factor((2, 3)) == expected_factor


def test_total_print_time() -> None:
    """Weighted sum over cells."""
    assert total_print_time({(0, 0): Shape.VERTICAL, (1, 0): Shape.HORIZONTAL}) == 8
