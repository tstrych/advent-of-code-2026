"""Empirical complexity: time a part at growing sizes, fit t ~ n^k, extrapolate to the real size.

  scale.py DAY PART --kw steps=1000,2000,4000,8000 [--target 1000000000]
      the part function must accept that keyword, e.g. def part2(data, steps=10**9)
  scale.py DAY PART --lines 50,100,200,400 [--target 1000]
      truncates the input to the first N lines (default target = full line count)

Prints ONE line. Exit 1 if the extrapolated time exceeds the budget.
"""

from __future__ import annotations

import argparse
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

from config.settings import settings
from lib.parsing import lines
from tools.answers import Part
from tools.day_files import input_dir
from tools.runner.launch import run_part
from tools.runner.wire import Answered, Crashed, RunOutcome, TimedOut, Todo
from tools.runtime import exit_with
from tools.verify.fit import Timing, above_noise, fit_exponent, format_estimate, is_accelerating


class ScaleCrashError(RuntimeError):
    """The part crashed at one of the sizes, so no fit is possible."""


@dataclass(frozen=True)
class Probe(ABC):
    """How to time a part at one size; the subclass says what a size is."""

    day: int
    part: Part
    filename: str
    budget: float

    @property
    @abstractmethod
    def label(self) -> str:
        """Name of the size axis as printed."""

    @abstractmethod
    def outcome(self, size: int) -> RunOutcome:
        """Run the part at this size."""

    def seconds(self, size: int) -> float:
        """Runtime at this size, infinite on timeout; ScaleCrashError on a crash."""
        match self.outcome(size):
            case TimedOut():
                return math.inf
            case Crashed(error=error):
                raise ScaleCrashError(f"scale ERR at {self.label}={size}: {error}")
            case Answered(seconds=elapsed):
                return elapsed
            case Todo():
                return 0


@dataclass(frozen=True)
class KeywordProbe(Probe):
    """Sizes are values of a keyword argument of the part function (`--kw knob=v1,v2`)."""

    knob: str

    @property
    def label(self) -> str:
        """The keyword."""
        return self.knob

    def outcome(self, size: int) -> RunOutcome:
        """Run the part with knob=size."""
        assignment = f"{self.knob}={size}"
        return run_part(self.day, self.part, self.filename, self.budget, assignments=[assignment])


@dataclass(frozen=True)
class LinesProbe(Probe):
    """Sizes are line counts: the input truncated to its first N lines (`--lines n1,n2`)."""

    @property
    def label(self) -> str:
        """`lines`."""
        return "lines"

    def outcome(self, size: int) -> RunOutcome:
        """Run the part on the first `size` lines of the input."""
        return run_part(self.day, self.part, self.filename, self.budget, lines=size)

    def full_line_count(self) -> int:
        """Line count of the whole input file (the default --lines target)."""
        return len(lines((input_dir(self.day) / self.filename).read_text()))


def measure(probe: Probe, sizes: list[int]) -> tuple[list[Timing], list[str]]:
    """Time each size until one times out: (points, printable timings); times are floored for log()."""
    points: list[Timing] = []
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
    parser.add_argument("part", type=Part.from_text)
    axis = parser.add_mutually_exclusive_group(required=True)
    axis.add_argument("--kw", help="name=v1,v2,v3")
    axis.add_argument("--lines", help="n1,n2,n3")
    parser.add_argument(
        "--target",
        type=float,
        default=argparse.SUPPRESS,
        help="size to extrapolate to (--kw: none by default; --lines: the full line count by default)",
    )
    parser.add_argument("--file", default=settings().paths.input_file)
    parser.add_argument("--budget", type=float, default=settings().limits.part_timeout_s)
    return parser


@dataclass(frozen=True)
class NoTarget:
    """No size to extrapolate to: only the exponent is fitted."""


type Target = float | NoTarget


def _probe_and_sizes(args: argparse.Namespace) -> tuple[Probe, list[int], Target]:
    """The probe, its sizes and the target: --target when given, else none (--kw) or the full line count."""
    run = (args.day, args.part, args.file, args.budget)
    given: Target = vars(args).get("target", NoTarget())
    if args.kw:
        knob, size_list = args.kw.split("=", 1)
        sizes = [int(float(size)) for size in size_list.split(",")]
        return KeywordProbe(*run, knob), sizes, given
    probe = LinesProbe(*run)
    target = probe.full_line_count() if isinstance(given, NoTarget) else given
    return probe, [int(size) for size in args.lines.split(",")], target


def _growth(usable: list[Timing]) -> tuple[str, float]:
    """`| ~O(n^k)` (+ ACCELERATING note) and the fitted exponent k."""
    exponent, slopes = fit_exponent(usable)
    note = settings().formats.scale_accelerating_note if is_accelerating(slopes) else ""
    return f" | ~O(n^{exponent:.1f}){note}", exponent


def _extrapolation(probe: Probe, last_point: Timing, exponent: float, target: float) -> tuple[str, bool]:
    """Projected runtime at the target size and whether it fits the budget."""
    last_size, last_seconds = last_point
    estimate = last_seconds * (target / last_size) ** exponent
    fits = estimate <= probe.budget
    verdict = "OK" if fits else "OVER BUDGET → change algorithm"
    return f" | at {probe.label}={target:.3g}: ~{format_estimate(estimate)} {verdict}", fits


def summarize(
    probe: Probe,
    sizes: list[int],
    points: list[Timing],
    target: Target,
) -> tuple[str, bool]:
    """The one output line (minus timings) and whether everything ran and fits the budget."""
    completed = len(points) == len(sizes)
    usable = above_noise(points)
    if len(usable) < settings().verify.scale_min_fit_points:
        too_fast = settings().formats.scale_too_fast_note
        return too_fast if points else f"{too_fast} (or it's already too slow)", completed
    growth, exponent = _growth(usable)
    if isinstance(target, NoTarget):
        return growth, completed
    projection, fits = _extrapolation(probe, usable[-1], exponent, target)
    return f"{growth}{projection}", completed and fits


def main() -> None:
    """CLI entry point."""
    probe, sizes, target = _probe_and_sizes(_parser().parse_args())
    try:
        points, timings = measure(probe, sizes)
    except ScaleCrashError as crash:
        print(crash)
        exit_with(1)
    summary, passed = summarize(probe, sizes, points, target)
    print(f"{probe.label} {' '.join(timings)}{summary}")
    exit_with(0 if passed else 1)


if __name__ == "__main__":
    main()
