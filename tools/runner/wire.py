"""The runner's wire format: the one JSON line tools/verify/run.py prints, read back as typed outcomes.

Run mode prints {"ans": str, "seconds": float}; diff mode prints {"diff": "agreed", "cases": int, "seconds": float}
or {"diff": "mismatch", "note": str}; either prints {"todo": true} when what it needs is not implemented yet.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum


class Mode(StrEnum):
    """What tools/verify/run.py does: run one part on a file, or compare it with its brute force."""

    RUN = "run"
    DIFF = "diff"


class DiffVerdict(StrEnum):
    """The `diff` value of a diff-mode line."""

    AGREED = "agreed"
    MISMATCH = "mismatch"


@dataclass(frozen=True)
class Answered:
    """The part returned an answer after `seconds`."""

    answer: str
    seconds: float


@dataclass(frozen=True)
class Todo:
    """The part (or, in diff mode, its brute force or generator) raised NotImplementedError or is missing."""


@dataclass(frozen=True)
class Crashed:
    """The part (or the runner) failed; `error` is the tail of its stderr or what was wrong with its output."""

    error: str


@dataclass(frozen=True)
class TimedOut:
    """The part was killed at the time limit."""


@dataclass(frozen=True)
class DiffAgreed:
    """Fast and brute force agreed on every one of `cases` random inputs."""

    cases: int


@dataclass(frozen=True)
class DiffMismatch:
    """Fast and brute force disagreed; `note` names the case, both answers and the input."""

    note: str


type RunOutcome = Answered | Todo | Crashed | TimedOut
type DiffOutcome = DiffAgreed | DiffMismatch | Todo | Crashed | TimedOut
type Typed[Outcome] = Callable[[dict[str, object]], Outcome]
type Settled[Outcome] = Outcome | Todo | Crashed | TimedOut


def _last_json_object(stdout: str) -> dict[str, object] | Crashed:
    raw: object = json.loads(stdout.strip().splitlines()[-1])
    if not isinstance(raw, dict):
        return Crashed(f"runner printed {raw!r}, expected a JSON object")
    return raw


def read_line[Outcome](stdout: str, typed: Typed[Outcome]) -> Outcome | Todo | Crashed:
    """The runner's last line: Todo for {"todo": true}, Crashed when it is no JSON object, else `typed` of it."""
    match _last_json_object(stdout):
        case Crashed() as malformed:
            return malformed
        case {"todo": True}:
            return Todo()
        case raw:
            return typed(raw)


def answered(raw: dict[str, object]) -> Answered | Crashed:
    """A run-mode line: the answer and its seconds; anything else is Crashed."""
    match raw:
        case {"ans": str() as answer, "seconds": int() | float() as seconds}:
            return Answered(answer, float(seconds))
        case _:
            return Crashed(f"runner printed {raw!r}, expected ans (string) and seconds (number), or todo")


def compared(raw: dict[str, object]) -> DiffAgreed | DiffMismatch | Crashed:
    """A diff-mode line: agreed on N cases or the mismatch note; anything else is Crashed."""
    match raw:
        case {"diff": DiffVerdict.AGREED, "cases": int() as cases}:
            return DiffAgreed(cases)
        case {"diff": DiffVerdict.MISMATCH, "note": str() as note}:
            return DiffMismatch(note)
        case _:
            return Crashed(f"runner printed {raw!r}, expected agreed with cases, mismatch with a note, or todo")
