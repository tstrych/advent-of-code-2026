"""Unit tests of the period logic."""

import pytest

from days.day04.solution.period import fits_period, shortest_period

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("barcode", "period", "expected"),
    [
        ("?rv", 1, False),
        ("?rv", 2, True),
        ("rgbrgbrgbr", 3, True),
        ("rgbrgbrgbr", 2, False),
        ("???", 1, True),
        ("rr", 5, True),
    ],
)
def test_fits_period(barcode: str, period: int, *, expected: bool) -> None:
    """A period fits when every residue class holds at most one known color."""
    assert fits_period(barcode, period) is expected


@pytest.mark.parametrize(
    ("barcode", "expected"),
    [
        ("rgbrgbrgbr", 3),
        ("?rv", 2),
        ("o??v???y", 5),
        ("??bg?v??", 4),
        ("??b?????", 1),
        ("???", 1),
    ],
)
def test_shortest_period_of_puzzle_cases(barcode: str, expected: int) -> None:
    """The cases from the puzzle text give their stated periods."""
    assert shortest_period(barcode) == expected


@pytest.mark.parametrize(("barcode", "expected"), [("r", 1), ("rv", 2)])
def test_shortest_period_of_tiny_barcodes(barcode: str, expected: int) -> None:
    """A single stripe and two different stripes need their full length."""
    assert shortest_period(barcode) == expected


def test_shortest_period_rejects_empty_barcode() -> None:
    """An empty barcode is reported with its value."""
    with pytest.raises(ValueError, match="''"):
        shortest_period("")
