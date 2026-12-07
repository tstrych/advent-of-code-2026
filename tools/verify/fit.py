"""The arithmetic of advent-of-code-measure-scaling: fit t ~ n^k, spot exponential growth, format durations."""

from __future__ import annotations

import math
from enum import IntEnum
from itertools import pairwise
from statistics import linear_regression

from config.settings import settings

type Size = int
type ElapsedSeconds = float
type Timing = tuple[Size, ElapsedSeconds]


class DurationUnit(IntEnum):
    """Units of a printed duration, largest first, valued in seconds; printed by their initial."""

    YEAR = 31_536_000
    DAY = 86_400
    HOUR = 3600
    MINUTE = 60

    @property
    def symbol(self) -> str:
        """y, d, h or m."""
        return self.name[0].lower()


def format_estimate(seconds: float) -> str:
    """Human duration: 1.2h, 3.0d, 0.52s."""
    for unit in DurationUnit:
        if seconds >= unit:
            return f"{seconds / unit:.1f}{unit.symbol}"
    return f"{seconds:.2f}s"


def fit_exponent(points: list[Timing]) -> tuple[float, list[float]]:
    """Least-squares k in log t = k log n + c, plus the local slopes between neighbours."""
    log_sizes = [math.log(size) for size, _ in points]
    log_times = [math.log(elapsed) for _, elapsed in points]
    exponent = linear_regression(log_sizes, log_times).slope
    steps = zip(pairwise(log_sizes), pairwise(log_times), strict=True)
    slopes = [linear_regression(*step).slope for step in steps]
    return exponent, slopes


def is_accelerating(slopes: list[float]) -> bool:
    """Local exponent grows a lot: exponential / state blow-up rather than a polynomial.

    The last local exponent must exceed the minimum slope and be the ratio times the first one (settings().verify).
    """
    thresholds = settings().verify
    if len(slopes) < thresholds.scale_min_fit_points:
        return False
    return slopes[-1] > max(thresholds.scale_acceleration_min_slope, slopes[0] * thresholds.scale_acceleration_ratio)


def above_noise(points: list[Timing]) -> list[Timing]:
    """Points slow enough to carry signal: timings below the noise floor (settings().verify) are noise."""
    noise_s = settings().verify.scale_noise_s
    return [point for point in points if point[1] >= noise_s]
