"""The runner's wire format: the one JSON line tools/verify/run.py prints, read back as typed outcomes."""

from __future__ import annotations

import json
from dataclasses import dataclass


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


def run_outcome(stdout: str) -> RunOutcome:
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
