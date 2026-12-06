"""Tests for the barcode period logic."""

import pytest

from days.day04.solution.period import fits_period, shortest_period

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


def test_fits_period() -> None:
    """A period fits only if every residue class holds one colour."""
    assert not fits_period("?rv", 1)
    assert fits_period("?rv", 2)


def test_empty_barcode_is_rejected() -> None:
    """No period exists for an empty barcode."""
    with pytest.raises(ValueError, match="no period"):
        shortest_period("")
