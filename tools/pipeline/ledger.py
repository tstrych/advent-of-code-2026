"""Bookkeeping of one part's rounds: cost, tokens, turns, runs, submissions, history and timing.

`runtime` stays NaN until the solution has run on the real input.
"""

from __future__ import annotations

import datetime as dt
import math
import time
from dataclasses import dataclass, field

from tools.pipeline import usage
from tools.pipeline.headless import ClaudeResult
from tools.pipeline.report import PartResult
from tools.pipeline.suite.roles import Cost, Role, RoleUsage, combine, no_cost
from tools.publishing import agent_log


@dataclass(frozen=True)
class NextRound:
    """A round step's verdict that the part goes on: to the implementer, or back to the planner next round."""


type Step = PartResult | NextRound


@dataclass(frozen=True)
class RunStart:
    """Who a headless run works as, for which part (0: the test phase) and round, and when it started."""

    part: int
    round_no: int
    role: Role
    model: str
    started_at: str

    @classmethod
    def now(cls, part: int, round_no: int, role: Role, model: str) -> RunStart:
        """A run starting at this moment (UTC)."""
        return cls(part, round_no, role, model, dt.datetime.now(dt.UTC).isoformat())


@dataclass
class PartLedger:
    """What a part's rounds spent and tried; `outcome` turns it into the part's PartResult."""

    cost: Cost = field(default_factory=no_cost)
    tokens: usage.Usage = field(default_factory=dict)
    role_tokens: RoleUsage = field(default_factory=dict)
    runs: list[agent_log.RunRecord] = field(default_factory=list)
    history: list[str] = field(default_factory=list)
    turns: int = 0
    submissions: int = 0
    wrong_answers: int = 0
    runtime: float = math.nan
    started: float = field(default_factory=time.monotonic)

    def add_run(self, reply: ClaudeResult, start: RunStart) -> None:
        """Count one headless Claude run: cost and tokens under its role, turns and its agent-log record."""
        self.cost[start.role] += reply.cost_usd
        self.tokens = usage.merge(self.tokens, reply.tokens)
        self.role_tokens = combine([self.role_tokens, {start.role: reply.tokens}])
        self.turns += reply.turns
        self.runs.append(
            {
                "part": start.part,
                "round": start.round_no,
                "role": start.role,
                "model": start.model,
                "session_id": reply.session_id,
                "started_at": start.started_at,
                "cost_usd": reply.cost_usd,
                "turns": reply.turns,
            }
        )

    def outcome(self, round_no: int, *, reason: str = "", answer: str = "") -> PartResult:
        """Final result; solved exactly when there is no failure reason."""
        return {
            "ok": not reason,
            "answer": answer,
            "round": round_no,
            "reason": reason,
            "history": self.history,
            "cost": self.cost,
            "tokens": self.tokens,
            "role_tokens": self.role_tokens,
            "seconds": time.monotonic() - self.started,
            "runtime": self.runtime,
            "turns": self.turns,
            "submissions": self.submissions,
            "runs": self.runs,
        }
