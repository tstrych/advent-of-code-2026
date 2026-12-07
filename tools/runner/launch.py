"""Run one part of a day's solution in a subprocess (tools/verify/run.py), so the time budget is a hard limit.

run_part(day, part, file, timeout)            the part as written on one input file
run_scaled(day, part, file, timeout, scaling) the same with one keyword set or the input cut (measure-scaling)
run_diff(day, part, timeout)                  the part against its brute force on random inputs (check --diff)
"""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import settings
from tools.answers import Part
from tools.process import Expired, run_in_root_within
from tools.runner import wire
from tools.runtime import python_executable


def solution_module(day: int, name: str = "solve") -> str:
    """Import path of a module in the day's solution package."""
    return f"days.day{day:02d}.solution.{name}"


@dataclass(frozen=True)
class WholeInput:
    """The part runs on the whole input file."""


@dataclass(frozen=True)
class FirstLines:
    """The part runs on the first `count` lines of the input file."""

    count: int

    @classmethod
    def from_text(cls, text: str) -> FirstLines:
        """`--lines N` as given on the command line."""
        return cls(int(text))


@dataclass(frozen=True)
class WithKeyword:
    """The part runs with one keyword argument set: `assignment` is `name=value`."""

    assignment: str


type Scaling = FirstLines | WithKeyword


def _command(day: int, part: Part, filename: str, mode: wire.Mode, *flags: str) -> list[str]:
    module = [python_executable(), "-m", "tools.verify.run"]
    return [*module, str(day), str(part), filename, "--mode", mode, *flags]


def _run[Outcome](command: list[str], timeout: float, typed: wire.Typed[Outcome]) -> wire.Settled[Outcome]:
    """Run the runner; killed means TimedOut, a non-zero exit Crashed with its stderr tail, else its typed line."""
    finished = run_in_root_within(command, timeout)
    if isinstance(finished, Expired):
        return wire.TimedOut()
    if not finished.succeeded:
        limits = settings().limits
        tail = finished.stderr.strip().splitlines()[-limits.error_tail_lines :] or ["?"]
        return wire.Crashed(" / ".join(tail)[: limits.error_max_chars])
    return wire.read_line(finished.stdout, typed)


def run_part(day: int, part: Part, filename: str, timeout: float) -> wire.RunOutcome:
    """Run one part on input/<filename> in a subprocess killed after `timeout` seconds."""
    return _run(_command(day, part, filename, wire.Mode.RUN), timeout, wire.answered)


def run_scaled(day: int, part: Part, filename: str, timeout: float, scaling: Scaling) -> wire.RunOutcome:
    """Like run_part, with one keyword argument set or the input cut to its first lines."""
    match scaling:
        case WithKeyword(assignment=assignment):
            flags = ("--kw", assignment)
        case FirstLines(count=count):
            flags = ("--lines", str(count))
    return _run(_command(day, part, filename, wire.Mode.RUN, *flags), timeout, wire.answered)


def run_diff(day: int, part: Part, timeout: float) -> wire.DiffOutcome:
    """Compare the part with its brute force on random small inputs (needs gen + bruteN in solve.py)."""
    return _run(_command(day, part, "-", wire.Mode.DIFF), timeout, wire.compared)
