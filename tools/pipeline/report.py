"""The daily status report: per-part outcome types and the e-mail (subject + body) built from them."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict

from tools.aoc import api
from tools.common import ROOT
from tools.ops import notify
from tools.pipeline import metrics, usage
from tools.publishing import agent_log, github

MAX_ROUNDS = 4
DEFAULT_PLAN_MODEL = "claude-opus-5-5"
DEFAULT_IMPL_MODEL = "claude-sonnet-5-5"
SUBJECT_REASON_CHARS = 70
SUBJECT_PACKAGE_CHARS = 63
PACKAGE_REQUEST = "PACKAGE REQUEST: "


class Cost(TypedDict):
    """Dollars spent per model role."""

    plan: float
    impl: float


class PartResult(TypedDict):
    """Outcome of one part: solved or not, in which round, why not, per-round history and cost."""

    ok: bool
    answer: str | None
    round: int | None
    reason: str
    history: list[str]
    cost: Cost
    tokens: usage.Usage
    seconds: float
    runtime: float | None
    turns: int
    submissions: int
    runs: list[agent_log.RunRecord]


def solved_earlier(answer: str) -> PartResult:
    """Result for a part whose answer an earlier run already got accepted."""
    return {
        "ok": True,
        "answer": answer,
        "round": None,
        "reason": "",
        "history": ["solved in an earlier run"],
        "cost": {"plan": 0, "impl": 0},
        "tokens": {},
        "seconds": 0,
        "runtime": None,
        "turns": 0,
        "submissions": 0,
        "runs": [],
    }


@dataclass(frozen=True)
class DayReport:
    """The status email for one day's run."""

    day: int
    outcomes: dict[int, PartResult]
    cfg: notify.AutoConfig
    dry: bool
    tokens: usage.Usage = field(default_factory=dict)

    @property
    def failed_part(self) -> int | None:
        """First part that was not solved, if any."""
        unsolved = [part for part, outcome in self.outcomes.items() if not outcome["ok"]]
        return unsolved[0] if unsolved else None

    def subject(self) -> str:
        """Status (solved with rounds, dry run, STUCK, package request) plus the day's list-price cost."""
        day_cost = usage.total(self.tokens).cost_usd
        failed = self.failed_part
        if failed is not None:
            return f"{self._failure_subject(failed)} · ${day_cost:.2f}"
        solved_rounds = [(part, outcome["round"]) for part, outcome in self.outcomes.items()]
        rounds = ", ".join(f"p{part} round {round_no}" for part, round_no in solved_rounds if round_no)
        if self.dry:
            return f"AoC day {self.day}: dry run OK ({rounds}) · ${day_cost:.2f}"
        verb = "re-solved (verified against accepted answers, not submitted)" if self.cfg.get("rerun") else "solved"
        return f"AoC {api.YEAR} day {self.day}: {verb} ⭐⭐ ({rounds}) · ${day_cost:.2f}"

    def body(self) -> str:
        """Per part: status + round, reason, history, cost; then resume hint, total cost and models."""
        lines: list[str] = []
        for part, outcome in self.outcomes.items():
            lines.extend(self._part_lines(part, outcome))
        failed = self.failed_part
        if failed is not None:
            resume = f"/day {self.day}" if failed == 1 else f"/part2 {self.day}"
            lines.append(f"Resume manually: cd {ROOT} && claude, then {resume}")
        lines.append(self._footer())
        lines.extend(metrics.code_stats(self.day).describe())
        lines.extend(usage.report_lines(self.tokens))
        return "\n".join(lines)

    def publish(self) -> str:
        """Push the day (when solved) and this e-mail to GitHub; dry runs are not published."""
        if self.dry:
            return "dry run, not published"
        runs = [run for outcome in self.outcomes.values() for run in outcome["runs"]]
        solved = self.failed_part is None
        return github.publish_day(self.day, self.subject(), self.body(), runs, solved=solved)

    def _failure_subject(self, failed: int) -> str:
        reason = self.outcomes[failed]["reason"]
        prefix = f"AoC {api.YEAR} day {self.day} part {failed}"
        if reason.startswith(PACKAGE_REQUEST):
            package = reason.removeprefix(PACKAGE_REQUEST)
            return f"{prefix}: needs a package: {package[:SUBJECT_PACKAGE_CHARS]}"
        return f"{prefix}: STUCK: {reason[:SUBJECT_REASON_CHARS]}"

    def _footer(self) -> str:
        """Total cost and the models used."""
        costs = [part_outcome["cost"] for part_outcome in self.outcomes.values()]
        total = sum(cost["plan"] + cost["impl"] for cost in costs)
        elapsed = metrics.format_duration(sum(outcome["seconds"] for outcome in self.outcomes.values()))
        plan_model = self.cfg.get("plan_model", DEFAULT_PLAN_MODEL)
        impl_model = self.cfg.get("impl_model", DEFAULT_IMPL_MODEL)
        return f"Day total: {elapsed} · ${total:.2f} · models: {plan_model} (plan) → {impl_model} (implement)\n"

    def _part_lines(self, part: int, outcome: PartResult) -> list[str]:
        when = f"round {outcome['round']} of {MAX_ROUNDS}" if outcome["round"] else "earlier run"
        if outcome["ok"]:
            lines = [f"Part {part}: SOLVED in {when}: answer {outcome['answer']}"]
        else:
            lines = [f"Part {part}: STUCK in {when}\n  Reason: {outcome['reason']}"]
        lines.extend(f"  - {event}" for event in outcome["history"])
        runtime = "n/a" if outcome["runtime"] is None else f"{outcome['runtime']:.3f}s"
        lines.append(
            f"  took {metrics.format_duration(outcome['seconds'])} · {outcome['turns']} Claude turns · "
            f"{outcome['submissions']} submission(s) · solution runs in {runtime}"
        )
        plan_cost, impl_cost = outcome["cost"]["plan"], outcome["cost"]["impl"]
        lines.append(f"  cost: plan (Opus) ${plan_cost:.2f} + implement (Sonnet) ${impl_cost:.2f}\n")
        return lines
