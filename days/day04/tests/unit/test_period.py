"""Tests for the barcode period logic."""

import pytest

from days.day04.solution.period import shortest_period

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("barcode", "period"),
    [
        ("rgbrgbrgbr", 3),
        ("?rv", 2),
        ("o??v???y", 5),
        ("??bg?v??", 4),
        ("??b?????", 1),
        ("???", 1),
    ],
)
def test_shortest_period(barcode: str, period: int) -> None:
    """The smallest period matching all known colours is found."""
    assert shortest_period(barcode) == period
