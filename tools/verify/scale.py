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
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar

from config.settings import settings
from lib.parsing import lines
from tools.common import input_dir
from tools.runner import Answered, Crashed, RunResult, TimedOut, Todo, run_part
from tools.verify.fit import Point, above_noise, fit_exponent, format_duration, is_accelerating


class Note(StrEnum):
    """Fixed remarks appended to the output line."""

    TOO_FAST = " | too fast to fit — use bigger sizes"
    ACCELERATING = " ACCELERATING (exponential/state blow-up?)"


class ScaleCrashError(RuntimeError):
    """The part crashed at one of the sizes, so no fit is possible."""


@dataclass(frozen=True)
class Probe:
    """How to time one size: via a keyword argument (`knob`) or by truncating the input to N lines."""

    day: int
    part: int
    filename: str
    budget: float
    knob: str

    lines_label: ClassVar[str] = "lines"

    @property
    def label(self) -> str:
        """Name of the size axis as printed: the keyword, or `lines` when truncating the input (knob "")."""
        return self.knob or self.lines_label

    def full_line_count(self) -> int:
        """Line count of the whole input file (the default --lines target)."""
        text = (input_dir(self.day) / self.filename).read_text()
        return len(lines(text))

    def seconds(self, size: int) -> float:
        """Runtime at this size, infinite on timeout; exits on a crash."""
        match self._run(size):
            case TimedOut():
                return math.inf
            case Crashed(err=error):
                raise ScaleCrashError(f"scale ERR at {self.label}={size}: {error}")
            case Answered(seconds=elapsed):
                return elapsed
            case Todo():
                return 0

    def _run(self, size: int) -> RunResult:
        if not self.knob:
            return run_part(self.day, self.part, self.filename, self.budget, lines=size)
        knob_value = f"{self.knob}={size}"
        return run_part(self.day, self.part, self.filename, self.budget, kw=[knob_value])


def measure(probe: Probe, sizes: list[int]) -> tuple[list[Point], list[str]]:
    """Time each size until one times out: (points, printable timings); times are floored for log()."""
    points: list[Point] = []
    timings: list[str] = []
    for size in sizes:
        elapsed = probe.seconds(size)
        if math.isinf(elapsed):
            timings.append(f"{size}:>{probe.budget:g}s")
            break
        points.append((size, max(elapsed, settings().verify.scale_log_safe_min_s)))
        timings.append(f"{size}:{elapsed:.3f}s")
    return points, timings


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("day", type=int)
    parser.add_argument("part", type=int)
    parser.add_argument("--kw", help="name=v1,v2,v3")
    parser.add_argument("--lines", help="n1,n2,n3")
    parser.add_argument("--target", type=float, default=0, help="size to extrapolate to (lines: 0 = all)")
    parser.add_argument("--file", default=settings().paths.input_file)
    parser.add_argument("--budget", type=float, default=settings().limits.part_timeout_s)
    return parser


def _probe_and_sizes(args: argparse.Namespace) -> tuple[Probe, list[int]]:
    """Build the probe and size list; in --lines mode the target defaults to the full line count."""
    if args.kw:
        knob, size_list = args.kw.split("=", 1)
        sizes = [int(float(size)) for size in size_list.split(",")]
        return Probe(args.day, args.part, args.file, args.budget, knob), sizes
    probe = Probe(args.day, args.part, args.file, args.budget, "")
    if not args.target:
        args.target = probe.full_line_count()
    return probe, [int(size) for size in args.lines.split(",")]


def _growth(usable: list[Point]) -> tuple[str, float]:
    """`| ~O(n^k)` (+ ACCELERATING note) and the fitted exponent k."""
    exponent, slopes = fit_exponent(usable)
    note = Note.ACCELERATING if is_accelerating(slopes) else ""
    return f" | ~O(n^{exponent:.1f}){note}", exponent


def _extrapolation(probe: Probe, last_point: Point, exponent: float, target: float) -> tuple[str, bool]:
    """Projected runtime at the target size and whether it fits the budget."""
    last_size, last_seconds = last_point
    estimate = last_seconds * (target / last_size) ** exponent
    fits = estimate <= probe.budget
    verdict = "OK" if fits else "OVER BUDGET → change algorithm"
    return f" | at {probe.label}={target:.3g}: ~{format_duration(estimate)} {verdict}", fits


def summarize(
    probe: Probe,
    sizes: list[int],
    points: list[Point],
    target: float,
) -> tuple[str, bool]:
    """The one output line (minus timings) and whether everything ran and fits the budget."""
    completed = len(points) == len(sizes)
    usable = above_noise(points)
    if len(usable) < settings().verify.scale_min_fit_points:
        return Note.TOO_FAST if points else f"{Note.TOO_FAST} (or it's already too slow)", completed
    growth, exponent = _growth(usable)
    if not target:
        return growth, completed
    projection, fits = _extrapolation(probe, usable[-1], exponent, target)
    return f"{growth}{projection}", completed and fits


def main() -> None:
    """CLI entry point."""
    parser = _parser()
    args = parser.parse_args()
    if bool(args.kw) == bool(args.lines):
        parser.error("use exactly one of --kw or --lines")
    probe, sizes = _probe_and_sizes(args)
    try:
        points, timings = measure(probe, sizes)
    except ScaleCrashError as crash:
        print(crash)
        parser.exit(1)
    summary, passed = summarize(probe, sizes, points, args.target)
    print(f"{probe.label} {' '.join(timings)}{summary}")
    parser.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
