"""Bookkeeping of one part's rounds, and the part's outcome types built from it.

A part ends Solved (answer and round), Stuck (reason and round), or SolvedEarlier (accepted in an earlier run,
nothing spent now). The solution's real-input runtime is Seconds once measured, NotMeasured until then.
"""

from __future__ import annotations

import time
from enum import Enum

from pydantic import Field
from whenever import Instant

from config.settings import settings
from lib.records import MutableRecord, Record
from tools.answers import Part
from tools.pipeline.accounting import usage
from tools.pipeline.accounting.spend import (
    Cost,
    Role,
    RoleUsage,
    Spend,
    Stage,
    merge_role_usages,
    no_cost,
    stage_label,
)
from tools.pipeline.headless import ClaudeRun
from tools.publishing import agent_log


class RunMode(Enum):
    """How advent-of-code-nightly runs a day: submit, dry (part 1 only, nothing sent), or re-run (checked offline)."""

    SUBMIT = "submit"
    DRY = "dry"
    RERUN = "rerun"

    @property
    def parts(self) -> tuple[Part, ...]:
        """The parts to solve: a dry run stops after part 1, whose answer it cannot submit to unlock part 2."""
        return (Part.ONE,) if self is RunMode.DRY else tuple(Part)

    def parts_of(self, day: int) -> tuple[Part, ...]:
        """The parts to solve on `day`: the event's last day has no part 2 puzzle, only the site's closing star."""
        if day == settings().website.last_day:
            return tuple(part for part in self.parts if part is Part.ONE)
        return self.parts


class Seconds(Record):
    """A measured runtime."""

    elapsed: float


class NotMeasured(Record):
    """The solution never ran on the real input."""


type Runtime = Seconds | NotMeasured


class Solved(Record):
    """The part's answer was found (and accepted, unless dry) in round `round_number`."""

    answer: str
    round_number: int
    runtime: Runtime
    spend: Spend


class Stuck(Record):
    """The part stopped unsolved in round `round_number`, for `reason`."""

    reason: str
    round_number: int
    runtime: Runtime
    spend: Spend


class SolvedEarlier(Record):
    """Advent of Code accepted `answer` in an earlier run, so this run spent nothing on the part."""

    answer: str

    @property
    def spend(self) -> Spend:
        """Nothing spent; the history says why."""
        return Spend(history=["solved in an earlier run"])


type PartOutcome = Solved | Stuck | SolvedEarlier


class NextRound(Record):
    """A round step's verdict that the part goes on: to the implementer, or back to the planner next round."""


type Step = Solved | Stuck | NextRound


class Verified(Record):
    """The implementation passes its check and answered the real input."""

    answer: str


class Problem(Record):
    """Why an implementation round failed; the planner revises next."""

    reason: str


class PackageNeeded(Record):
    """The implementer asked for a package, or the solution imports one that is not installed."""

    request: str


type RoundOutcome = Verified | Problem | PackageNeeded


class RunStart(Record):
    """Who a headless run works as, at which stage and round, and when it started."""

    stage: Stage
    round_number: int
    role: Role
    model: str
    started_at: Instant

    @classmethod
    def now(cls, stage: Stage, round_number: int, role: Role, model: str) -> RunStart:
        """A run starting at this moment."""
        return cls(stage=stage, round_number=round_number, role=role, model=model, started_at=Instant.now())


class RunLedger(MutableRecord):
    """What one part, the test phase or the review loop spent and tried; `solved` / `stuck` end a part."""

    cost: Cost = Field(default_factory=no_cost)
    tokens: usage.Usage = Field(default_factory=dict)
    role_tokens: RoleUsage = Field(default_factory=dict)
    runs: list[agent_log.RunRecord] = Field(default_factory=list)
    history: list[str] = Field(default_factory=list)
    turns: int = 0
    submissions: int = 0
    wrong_answers: int = 0
    runtime: Runtime = Field(default_factory=NotMeasured)
    started: float = Field(default_factory=time.monotonic)

    def add_run(self, reply: ClaudeRun, start: RunStart) -> None:
        """Count one headless Claude run: cost and tokens under its role, turns and its agent-log record."""
        self.cost[start.role] += reply.cost_usd
        self.tokens = usage.merge(self.tokens, reply.tokens)
        self.role_tokens = merge_role_usages([self.role_tokens, {start.role: reply.tokens}])
        self.turns += reply.turns
        record = agent_log.RunRecord(
            stage=stage_label(start.stage),
            round_number=start.round_number,
            role_name=start.role,
            model=start.model,
            session_id=reply.transcript_id,
            started_at=start.started_at,
            cost_usd=reply.cost_usd,
            turns=reply.turns,
        )
        self.runs.append(record)

    def spend(self) -> Spend:
        """What was spent so far, timed up to now."""
        return Spend(
            cost=self.cost,
            tokens=self.tokens,
            role_tokens=self.role_tokens,
            seconds=time.monotonic() - self.started,
            turns=self.turns,
            submissions=self.submissions,
            runs=self.runs,
            history=self.history,
        )

    def solved(self, round_number: int, answer: str) -> Solved:
        """The part solved with `answer` in `round_number`."""
        return Solved(answer=answer, round_number=round_number, runtime=self.runtime, spend=self.spend())

    def stuck(self, round_number: int, reason: str) -> Stuck:
        """The part given up in `round_number` for `reason`."""
        return Stuck(reason=reason, round_number=round_number, runtime=self.runtime, spend=self.spend())
