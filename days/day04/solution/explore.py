"""Planner analysis of the joined barcode for part 2."""

import time

from days.day04.solution.constants import UNKNOWN_COLOR
from days.day04.solution.period import shortest_period


def explore(text: str) -> str:
    """Report joined length, known share and naive scan timing."""
    barcode = "".join(text.split())
    started = time.perf_counter()
    period = shortest_period(barcode)
    elapsed = time.perf_counter() - started
    known = sum(1 for char in barcode if char != UNKNOWN_COLOR)
    return f"length={len(barcode)} known={known} naive_period={period} seconds={elapsed:.2f}"
