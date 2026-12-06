"""Shortest repeating instruction of a partially readable barcode."""

import deal

from days.day04.solution.constants import UNKNOWN_COLOR


def is_positive_period(period: int) -> bool:
    """Tell whether a period is at least one stripe long."""
    return period >= 1


def _single_colored(stripes: str) -> bool:
    known_colors = set(stripes) - {UNKNOWN_COLOR}
    return len(known_colors) <= 1


def fits_period(barcode: str, period: int) -> bool:
    """Tell whether repeating some string of this length can print the barcode."""
    return all(_single_colored(barcode[start::period]) for start in range(period))


@deal.post(is_positive_period)
def shortest_period(barcode: str) -> int:
    """Return the smallest period that fits the barcode."""
    for period in range(1, len(barcode) + 1):
        if fits_period(barcode, period):
            return period
    raise ValueError(f"no period fits barcode {barcode!r}")
