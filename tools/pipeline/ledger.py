"""Bookkeeping of one part's rounds: cost, tokens, turns, runs, submissions, history and timing.

`runtime` stays NaN until the solution has run on the real input.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from enum import StrEnum

from tools.pipeline import usage
from tools.pipeline.headless import ClaudeResult
from tools.pipeline.report import Cost, PartResult
from tools.publishing import agent_log


@dataclass(frozen=True)
class NextRound:
    """A round step's verdict that the part goes on: to the implementer, or back to the planner next round."""


type Step = PartResult | NextRound


class Role(StrEnum):
    """Who a headless Claude run worked as (also the agent-log `role`)."""

    PLAN = "plan"
    IMPLEMENT = "implement"


def _no_cost() -> Cost:
    return {"plan": 0, "impl": 0}


@dataclass
class PartLedger:
    """What a part's rounds spent and tried; `outcome` turns it into the part's PartResult."""

    cost: Cost = field(default_factory=_no_cost)
    tokens: usage.Usage = field(default_factory=dict)
    runs: list[agent_log.RunRecord] = field(default_factory=list)
    history: list[str] = field(default_factory=list)
    turns: int = 0
    submissions: int = 0
    wrong_answers: int = 0
    runtime: float = math.nan
    started: float = field(default_factory=time.monotonic)

    def add_run(self, reply: ClaudeResult, run: agent_log.RunRecord) -> None:
        """Count one headless Claude run: cost under its role, tokens, turns and its agent-log record."""
        if run["role"] == Role.PLAN:
            self.cost["plan"] += reply.cost_usd
        else:
            self.cost["impl"] += reply.cost_usd
        self.tokens = usage.merge(self.tokens, reply.tokens)
        self.turns += reply.turns
        self.runs.append(run)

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
            "seconds": time.monotonic() - self.started,
            "runtime": self.runtime,
            "turns": self.turns,
            "submissions": self.submissions,
            "runs": self.runs,
        }
