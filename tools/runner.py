"""Run one part of a day's solution in a subprocess, so the time budget is a hard limit."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TypedDict, Unpack

from config.settings import settings
from tools.answers import Part
from tools.process import Expired, run_in_root_within
from tools.runtime import python_executable


def solution_module(day: int, name: str = "solve") -> str:
    """Import path of a module in the day's solution package."""
    return f"days.day{day:02d}.solution.{name}"


@dataclass(frozen=True)
class Answered:
    """The part returned an answer after `seconds`, with the runner's remarks (diff mode only, so usually none)."""

    answer: str
    seconds: float
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Todo:
    """The part raised NotImplementedError."""


@dataclass(frozen=True)
class Crashed:
    """The part (or the runner) failed; `error` is the tail of its stderr or what was wrong with its output."""

    error: str


@dataclass(frozen=True)
class TimedOut:
    """The part was killed at the time limit."""


type RunOutcome = Answered | Todo | Crashed | TimedOut


class RunOptions(TypedDict, total=False):
    """Optional knobs of run_part: keyword assignments (`name=value`), input truncation, run|diff mode."""

    assignments: list[str]
    lines: int
    mode: str


def run_part(
    day: int,
    part: Part,
    filename: str,
    timeout: float,
    **options: Unpack[RunOptions],
) -> RunOutcome:
    """Run one part in a subprocess (so timeouts are hard)."""
    mode = options.get("mode", "run")
    cmd = [python_executable(), "-m", "tools.verify.run", str(day), str(part), filename, "--mode", mode]
    for assignment in options.get("assignments", []):
        cmd.extend(("--kw", assignment))
    match options:
        case {"lines": int() as line_count}:
            cmd.extend(("--lines", str(line_count)))
        case _:
            pass
    finished = run_in_root_within(cmd, timeout)
    if isinstance(finished, Expired):
        return TimedOut()
    if not finished.succeeded:
        tail = finished.stderr.strip().splitlines() or ["?"]
        limits = settings().limits
        return Crashed(" / ".join(tail[-limits.error_tail_lines :])[: limits.error_max_chars])
    return _validated_run_outcome(finished.stdout)


def _validated_run_outcome(stdout: str) -> RunOutcome:
    """The outcome in the runner's last JSON line (tools/verify/run.py's wire format); malformed means Crashed."""
    raw: object = json.loads(stdout.strip().splitlines()[-1])
    if not isinstance(raw, dict):
        return Crashed(f"runner printed {raw!r}, expected a JSON object")
    if raw.get("todo") is True:
        return Todo()
    answer = raw.get("ans")
    seconds = raw.get("seconds")
    if not isinstance(answer, str) or not isinstance(seconds, int | float):
        return Crashed(f"runner printed {raw!r}, expected ans (string) and seconds (number), or todo")
    note = raw.get("note")
    return Answered(answer, float(seconds), (note,) if isinstance(note, str) else ())
