"""Tests for the day 04 entry point."""

import pytest

from days.day04.solution import solve

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("text", "period"),
    [
        ("rro??\n?g\n?g???\n??r?????\n??g?\n??\nyy?v?o\n???v\nb?g??\n?y??v?or\n????r?o\n??\n?????\n?r??v?r\n", 16),
    ],
)
def test_part2_joins_all_lines_into_one_barcode(text: str, period: int) -> None:
    """Lines are concatenated without separators before finding the period."""
    assert solve.part2(solve.parse(text)) == period
