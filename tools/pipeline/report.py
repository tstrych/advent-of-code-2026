"""The daily status report: per-part outcome types and the e-mail (subject + body) built from them."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TypedDict

from config.sections.automation import PipelineSettings
from config.settings import project_root, settings
from tools.pipeline import metrics, usage
from tools.publishing import agent_log, github


class Cost(TypedDict):
    """Dollars spent per model role."""

    plan: float
    impl: float


class PartResult(TypedDict):
    """Outcome of one part: solved or not, in which round, why not, per-round history and cost.

    `answer` is "" when unsolved, `round` 0 when solved in an earlier run, `runtime` NaN when never measured.
    """

    ok: bool
    answer: str
    round: int
    reason: str
    history: list[str]
    cost: Cost
    tokens: usage.Usage
    seconds: float
    runtime: float
    turns: int
    submissions: int
    runs: list[agent_log.RunRecord]


def solved_earlier(answer: str) -> PartResult:
    """Result for a part whose answer an earlier run already got accepted."""
    return {
        "ok": True,
        "answer": answer,
        "round": 0,
        "reason": "",
        "history": ["solved in an earlier run"],
        "cost": {"plan": 0, "impl": 0},
        "tokens": {},
        "seconds": 0,
        "runtime": math.nan,
        "turns": 0,
        "submissions": 0,
        "runs": [],
    }


@dataclass(frozen=True)
class DayReport:
    """The status email for one day's run."""

    day: int
    outcomes: dict[int, PartResult]
    pipeline: PipelineSettings
    dry: bool
    tokens: usage.Usage = field(default_factory=dict)

    @property
    def unsolved_parts(self) -> tuple[int, ...]:
        """The parts that were not solved, in order (the first one is the part that failed)."""
        return tuple(part for part, outcome in self.outcomes.items() if not outcome["ok"])

    def subject(self) -> str:
        """Status (solved with rounds, dry run, STUCK, package request) plus the day's list-price cost."""
        day_cost = usage.total(self.tokens).cost_usd
        unsolved = self.unsolved_parts
        if unsolved:
            return f"{self._failure_subject(unsolved[0])} · ${day_cost:.2f}"
        solved_rounds = [(part, outcome["round"]) for part, outcome in self.outcomes.items()]
        rounds = ", ".join(f"p{part} round {round_no}" for part, round_no in solved_rounds if round_no)
        if self.dry:
            return f"AoC day {self.day}: dry run OK ({rounds}) · ${day_cost:.2f}"
        verb = "re-solved (verified against accepted answers, not submitted)" if self.pipeline.rerun else "solved"
        return f"AoC {settings().aoc.year} day {self.day}: {verb} ⭐⭐ ({rounds}) · ${day_cost:.2f}"

    def body(self) -> str:
        """Per part: status + round, reason, history, cost; then resume hint, total cost and models."""
        lines: list[str] = []
        for part, outcome in self.outcomes.items():
            lines.extend(self._part_lines(part, outcome))
        unsolved = self.unsolved_parts
        if unsolved:
            resume = f"/day {self.day}" if unsolved[0] == 1 else f"/part2 {self.day}"
            lines.append(f"Resume manually: cd {project_root()} && claude, then {resume}")
        lines.append(self._footer())
        lines.extend(metrics.code_stats(self.day).describe())
        lines.extend(usage.report_lines(self.tokens))
        return "\n".join(lines)

    def publish(self) -> str:
        """Push the day (when solved) and this e-mail to GitHub; dry runs are not published."""
        if self.dry:
            return "dry run, not published"
        runs = [run for outcome in self.outcomes.values() for run in outcome["runs"]]
        solved = not self.unsolved_parts
        return github.publish_day(self.day, self.subject(), self.body(), runs, solved=solved)

    def _failure_subject(self, failed: int) -> str:
        reason = self.outcomes[failed]["reason"]
        prefix = f"AoC {settings().aoc.year} day {self.day} part {failed}"
        if reason.startswith(self.pipeline.package_request_prefix):
            package = reason.removeprefix(self.pipeline.package_request_prefix)
            return f"{prefix}: needs a package: {package[: self.pipeline.subject_package_chars]}"
        return f"{prefix}: STUCK: {reason[: self.pipeline.subject_reason_chars]}"

    def _footer(self) -> str:
        """Total cost and the models used."""
        costs = [part_outcome["cost"] for part_outcome in self.outcomes.values()]
        total = sum(cost["plan"] + cost["impl"] for cost in costs)
        elapsed = metrics.format_duration(sum(outcome["seconds"] for outcome in self.outcomes.values()))
        plan_model, impl_model = self.pipeline.plan_model, self.pipeline.impl_model
        return f"Day total: {elapsed} · ${total:.2f} · models: {plan_model} (plan) → {impl_model} (implement)\n"

    def _part_lines(self, part: int, outcome: PartResult) -> list[str]:
        when = f"round {outcome['round']} of {self.pipeline.max_rounds}" if outcome["round"] else "earlier run"
        if outcome["ok"]:
            lines = [f"Part {part}: SOLVED in {when}: answer {outcome['answer']}"]
        else:
            lines = [f"Part {part}: STUCK in {when}\n  Reason: {outcome['reason']}"]
        lines.extend(f"  - {event}" for event in outcome["history"])
        runtime = "n/a" if math.isnan(outcome["runtime"]) else f"{outcome['runtime']:.3f}s"
        lines.append(
            f"  took {metrics.format_duration(outcome['seconds'])} · {outcome['turns']} Claude turns · "
            f"{outcome['submissions']} submission(s) · solution runs in {runtime}"
        )
        plan_cost, impl_cost = outcome["cost"]["plan"], outcome["cost"]["impl"]
        lines.append(f"  cost: plan (Opus) ${plan_cost:.2f} + implement (Sonnet) ${impl_cost:.2f}\n")
        return lines
