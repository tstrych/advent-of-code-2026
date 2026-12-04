"""The per-day log of answers given to AoC (days/dayNN/output/attempts.json).

It refuses guesses AoC would reject anyway (repeated, or ruled out by an earlier "too high"/"too low"),
which saves lockout minutes, and it answers re-runs offline from the answer AoC already accepted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum

from whenever import Instant

from tools.answers import Part
from tools.clock import iso_seconds, parse_attempt_time
from tools.day_files import output_files

type AttemptRow = dict[str, str | int]


class Verdict(StrEnum):
    """What came of an answer: AoC's verdicts plus the ones decided locally (rejected, rate limited)."""

    RIGHT = "right"
    TOO_HIGH = "too high"
    TOO_LOW = "too low"
    ALREADY_SOLVED = "already solved"
    WRONG = "wrong"
    REJECTED = "rejected"
    RATE_LIMITED = "rate limited"

    @property
    def judged(self) -> bool:
        """True when the answer was judged (by AoC or the accepted answer on record); False for local refusals."""
        return self not in {Verdict.REJECTED, Verdict.RATE_LIMITED}


@dataclass(frozen=True)
class Outcome:
    """A verdict plus its detail: the reason of a refusal, the wait of a rate limit, a remark on a judgement."""

    verdict: Verdict
    detail: str = ""

    def __str__(self) -> str:
        """`rejected: <reason>`, `rate limited: <wait>`, `wrong (<remark>)`, or the bare verdict."""
        if not self.detail:
            return str(self.verdict)
        if self.verdict.judged:
            return f"{self.verdict} ({self.detail})"
        return f"{self.verdict}: {self.detail}"


@dataclass(frozen=True)
class Allowed:
    """The answer may be sent to AoC."""


@dataclass(frozen=True)
class Refused:
    """The answer must not be sent: AoC would reject it anyway, for `reason`."""

    reason: str

    def outcome(self) -> Outcome:
        """The REJECTED outcome this refusal stands for."""
        return Outcome(Verdict.REJECTED, self.reason)


type Clearance = Allowed | Refused


@dataclass(frozen=True)
class Attempt:
    """One answer given to AoC; stored as {"part", "answer", "result", "at"} with `at` in ISO 8601 UTC."""

    part: Part
    answer: str
    verdict: str
    at: Instant

    @classmethod
    def from_row(cls, row: AttemptRow) -> Attempt:
        """Parse one attempts.json row; `at` may be the legacy local-time shape, garbled raises TimestampError."""
        return cls(
            part=Part(int(row["part"])),
            answer=str(row["answer"]),
            verdict=str(row["result"]),
            at=parse_attempt_time(str(row["at"])),
        )

    def to_row(self) -> AttemptRow:
        """The attempts.json row (key order and the "result" key kept for existing files)."""
        answered_at = iso_seconds(self.at)
        return {"part": self.part.value, "answer": self.answer, "result": self.verdict, "at": answered_at}

    def rules_out(self, answer: str) -> bool:
        """True if this earlier "too high"/"too low" verdict makes `answer` impossible."""
        numbers = (answer.lstrip("-"), self.answer.lstrip("-"))
        if not all(number.isdigit() for number in numbers):
            return False
        guess, previous = int(answer), int(self.answer)
        if self.verdict == Verdict.TOO_HIGH:
            return guess >= previous
        return self.verdict == Verdict.TOO_LOW and guess <= previous


class AttemptLog:
    """Answers given so far for one day, both parts."""

    def __init__(self, day: int) -> None:
        """Load the day's attempts.json (no file: no attempts yet)."""
        self.path = output_files(day).attempts
        stored = json.loads(self.path.read_text()) if self.path.exists() else []
        self.attempts = [Attempt.from_row(row) for row in stored]

    def for_part(self, part: Part) -> list[Attempt]:
        """Earlier attempts for one part, oldest first."""
        return [attempt for attempt in self.attempts if attempt.part == part]

    def refusal(self, part: Part, answer: str) -> Clearance:
        """Refused (repeated or impossible guess, with the reason) or Allowed."""
        for earlier in self.for_part(part):
            if earlier.answer == answer:
                return Refused(f"already tried {answer} ({earlier.verdict})")
            if earlier.rules_out(answer):
                return Refused(f"{answer} impossible, {earlier.answer} was {earlier.verdict}")
        return Allowed()

    def offline_verdict(self, part: Part, answer: str) -> Outcome:
        """Re-run verdict without AoC: compare with the answer AoC accepted earlier."""
        accepted = [attempt.answer for attempt in self.for_part(part) if attempt.verdict == Verdict.RIGHT]
        if not accepted:
            return Outcome(Verdict.REJECTED, "no accepted answer on record to compare with")
        if answer == accepted[-1]:
            return Outcome(Verdict.RIGHT)
        return Outcome(Verdict.WRONG, "differs from the answer AoC accepted")

    def record(self, part: Part, answer: str, outcome: Outcome) -> None:
        """Append an outcome (stored as its text), stamped now to the second (what the file keeps), and save."""
        answered_at = Instant.now().round("second", mode="floor")
        self.attempts.append(Attempt(part, answer, str(outcome), answered_at))
        rows = [attempt.to_row() for attempt in self.attempts]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(f"{json.dumps(rows, indent=1)}\n")
