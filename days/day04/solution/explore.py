"""Planner analysis of the joined barcode for part 2."""

import time


def _fits(barcode: str, period: int) -> bool:
    """Return whether every residue class holds at most one known colour."""
    for start in range(period):
        colours = set(barcode[start::period])
        colours.discard("?")
        if len(colours) > 1:
            return False
    return True


def _first_fitting_period(barcode: str) -> int:
    """Return the smallest period that fits the barcode."""
    for candidate in range(1, len(barcode) + 1):
        if _fits(barcode, candidate):
            return candidate
    raise ValueError(f"no period fits barcode of length {len(barcode)}")


def explore(text: str) -> str:
    """Report joined length, known share and naive scan timing."""
    barcode = "".join(text.split())
    started = time.perf_counter()
    period = _first_fitting_period(barcode)
    elapsed = time.perf_counter() - started
    known = sum(1 for char in barcode if char != "?")
    return f"length={len(barcode)} known={known} naive_period={period} seconds={elapsed:.2f}"
