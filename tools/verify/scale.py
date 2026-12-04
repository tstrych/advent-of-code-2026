"""Empirical complexity: time a part at growing sizes, fit t ~ n^k, extrapolate to the real size.

  scale.py DAY PART --kw steps=1000,2000,4000,8000 --target 1000000000
      the part function must accept that keyword, e.g. def part2(data, steps=10**9)
  scale.py DAY PART --lines 50,100,200,400 [--target 1000]
      truncates the input to the first N lines (default target = full line count)

Prints ONE line. Exit 1 if the extrapolated time exceeds the budget.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from itertools import pairwise
from statistics import linear_regression

from tools.common import DEFAULT_TIMEOUT, RunResult, input_dir, run_part

LINES_LABEL = "lines"
LOG_SAFE_MIN_SECONDS = 1e-6
NOISE_SECONDS = 0.005
ACCELERATION_MIN_SLOPE = 1.5
ACCELERATION_RATIO = 1.5
MIN_FIT_POINTS = 2
TOO_FAST = " | too fast to fit — use bigger sizes"
ACCELERATING_NOTE = " ACCELERATING (exponential/state blow-up?)"
DURATION_UNITS = (("y", 31_536_000), ("d", 86_400), ("h", 3600), ("m", 60))

type Size = int
type Seconds = float
type Point = tuple[Size, Seconds]


@dataclass(frozen=True)
class Probe:
    """How to time one size: via a keyword argument (`knob`) or by truncating the input to N lines."""

    day: int
    part: int
    filename: str
    budget: float
    knob: str | None

    @property
    def label(self) -> str:
        """Name of the size axis as printed."""
        return self.knob or LINES_LABEL

    def full_line_count(self) -> int:
        """Line count of the whole input file (the default --lines target)."""
        text = (input_dir(self.day) / self.filename).read_text()
        return len(text.strip("\n").split("\n"))

    def seconds(self, size: int) -> float | None:
        """Runtime at this size, None on timeout; exits on a crash."""
        outcome = self._run(size)
        if outcome.get("timeout"):
            return None
        error = outcome.get("err")
        if error is not None:
            print(f"scale ERR at {self.label}={size}: {error}")
            sys.exit(1)
        return outcome.get("seconds", 0)

    def _run(self, size: int) -> RunResult:
        if self.knob is None:
            return run_part(self.day, self.part, self.filename, self.budget, lines=size)
        knob_value = f"{self.knob}={size}"
        return run_part(self.day, self.part, self.filename, self.budget, kw=[knob_value])


def format_duration(seconds: float) -> str:
    """Human duration: 1.2h, 3.0d, 0.52s."""
    for unit, unit_seconds in DURATION_UNITS:
        if seconds >= unit_seconds:
            return f"{seconds / unit_seconds:.1f}{unit}"
    return f"{seconds:.2f}s"


def measure(probe: Probe, sizes: list[int]) -> tuple[list[Point], list[str]]:
    """Time each size until one times out: (points, printable timings); times are floored for log()."""
    points: list[Point] = []
    timings: list[str] = []
    for size in sizes:
        elapsed = probe.seconds(size)
        if elapsed is None:
            timings.append(f"{size}:>{probe.budget:g}s")
            break
        points.append((size, max(elapsed, LOG_SAFE_MIN_SECONDS)))
        timings.append(f"{size}:{elapsed:.3f}s")
    return points, timings


def fit_exponent(points: list[Point]) -> tuple[float, list[float]]:
    """Least-squares k in log t = k log n + c, plus the local slopes between neighbours."""
    log_sizes = [math.log(size) for size, _ in points]
    log_times = [math.log(elapsed) for _, elapsed in points]
    exponent = linear_regression(log_sizes, log_times).slope
    steps = zip(pairwise(log_sizes), pairwise(log_times), strict=True)
    slopes = [linear_regression(*step).slope for step in steps]
    return exponent, slopes


def is_accelerating(slopes: list[float]) -> bool:
    """Local exponent grows a lot: exponential / state blow-up rather than a polynomial.

    The last local exponent must exceed ACCELERATION_MIN_SLOPE and be ACCELERATION_RATIO times the first one.
    """
    if len(slopes) < MIN_FIT_POINTS:
        return False
    return slopes[-1] > max(ACCELERATION_MIN_SLOPE, slopes[0] * ACCELERATION_RATIO)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("day", type=int)
    parser.add_argument("part", type=int)
    parser.add_argument("--kw", help="name=v1,v2,v3")
    parser.add_argument("--lines", help="n1,n2,n3")
    parser.add_argument("--target", type=float)
    parser.add_argument("--file", default="input.txt")
    parser.add_argument("--budget", type=float, default=DEFAULT_TIMEOUT)
    args = parser.parse_args()
    if bool(args.kw) == bool(args.lines):
        parser.error("use exactly one of --kw or --lines")
    return args


def _probe_and_sizes(args: argparse.Namespace) -> tuple[Probe, list[int]]:
    """Build the probe and size list; in --lines mode the target defaults to the full line count."""
    if args.kw:
        knob, size_list = args.kw.split("=", 1)
        sizes = [int(float(size)) for size in size_list.split(",")]
        return Probe(args.day, args.part, args.file, args.budget, knob), sizes
    probe = Probe(args.day, args.part, args.file, args.budget, None)
    if args.target is None:
        args.target = probe.full_line_count()
    return probe, [int(size) for size in args.lines.split(",")]


def _growth(usable: list[Point]) -> tuple[str, float]:
    """`| ~O(n^k)` (+ ACCELERATING note) and the fitted exponent k."""
    exponent, slopes = fit_exponent(usable)
    note = ACCELERATING_NOTE if is_accelerating(slopes) else ""
    return f" | ~O(n^{exponent:.1f}){note}", exponent


def _extrapolation(probe: Probe, last_point: Point, exponent: float, target: float) -> tuple[str, bool]:
    """Projected runtime at the target size and whether it fits the budget."""
    last_size, last_seconds = last_point
    estimate = last_seconds * (target / last_size) ** exponent
    fits = estimate <= probe.budget
    verdict = "OK" if fits else "OVER BUDGET → change algorithm"
    return f" | at {probe.label}={target:.3g}: ~{format_duration(estimate)} {verdict}", fits


def above_noise(points: list[Point]) -> list[Point]:
    """Points slow enough to carry signal: below NOISE_SECONDS timings are noise."""
    return [point for point in points if point[1] >= NOISE_SECONDS]


def summarize(
    probe: Probe,
    sizes: list[int],
    points: list[Point],
    target: float | None,
) -> tuple[str, bool]:
    """The one output line (minus timings) and whether everything ran and fits the budget."""
    completed = len(points) == len(sizes)
    usable = above_noise(points)
    if len(usable) < MIN_FIT_POINTS:
        return TOO_FAST if points else f"{TOO_FAST} (or it's already too slow)", completed
    growth, exponent = _growth(usable)
    if not target:
        return growth, completed
    projection, fits = _extrapolation(probe, usable[-1], exponent, target)
    return f"{growth}{projection}", completed and fits


def main() -> None:
    """CLI entry point."""
    args = _parse_args()
    probe, sizes = _probe_and_sizes(args)
    points, timings = measure(probe, sizes)
    summary, passed = summarize(probe, sizes, points, args.target)
    print(f"{probe.label} {' '.join(timings)}{summary}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
