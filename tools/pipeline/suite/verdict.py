"""The test phase's outcome and how the report shows it: per-kind tallies, coverage and the verdict.

A suite is GREEN only when `aoc-test N` passed, every required kind has a passing test and coverage reaches the
floor; anything else is RED, and a red day is not published. A phase that never ran (dry run, stuck part) is
SKIPPED and does not block publishing.
"""

from __future__ import annotations

from enum import StrEnum
from typing import TypedDict

from config.settings import settings
from tools.kinds import KindTally, SuiteSummary, missing_kinds
from tools.pipeline import metrics, usage
from tools.pipeline.suite.roles import Cost, Role, RoleUsage, no_cost
from tools.publishing import agent_log


class SuiteStatus(StrEnum):
    """Whether the day's test suite gates publishing."""

    GREEN = "green"
    RED = "red"
    SKIPPED = "skipped"


class SuiteResult(TypedDict):
    """Outcome of one day's test phase: the last aoc-test summary plus what the phase spent."""

    status: SuiteStatus
    reason: str
    summary: SuiteSummary
    fix_rounds: int
    cost: Cost
    role_tokens: RoleUsage
    tokens: usage.Usage
    seconds: float
    turns: int
    runs: list[agent_log.RunRecord]


def empty_summary(failure: str) -> SuiteSummary:
    """A red summary for a run that produced none; `failure` says why ("" for a phase that never ran)."""
    return {"green": False, "kinds": {}, "coverage": 0, "failures": [failure] if failure else []}


def passes(summary: SuiteSummary) -> bool:
    """Green, every required kind present and coverage at or above the day floor."""
    floor = settings().testing.day_coverage_floor
    return summary["green"] and not missing_kinds(summary) and summary["coverage"] >= floor


def skipped(reason: str) -> SuiteResult:
    """The phase did not run (dry run, stuck part)."""
    return {
        "status": SuiteStatus.SKIPPED,
        "reason": reason,
        "summary": empty_summary(""),
        "fix_rounds": 0,
        "cost": no_cost(),
        "role_tokens": {},
        "tokens": {},
        "seconds": 0,
        "turns": 0,
        "runs": [],
    }


def passed_count(summary: SuiteSummary) -> int:
    """Tests that passed, all kinds together."""
    return sum(tally["passed"] for tally in summary["kinds"].values())


def subject_tag(suite: SuiteResult) -> str:
    """The subject's tests part: "tests 23✓", "TESTS RED", or "" when the phase was skipped."""
    status = suite["status"]
    if status is SuiteStatus.GREEN:
        return f"tests {passed_count(suite['summary'])}✓"
    return "TESTS RED" if status is SuiteStatus.RED else ""


def red_digest(suite: SuiteResult) -> str:
    """One line for a red suite: missing kinds, coverage against the floor and the first failing ids."""
    summary = suite["summary"]
    missing = ", ".join(missing_kinds(summary)) or "none"
    floor = settings().testing.day_coverage_floor
    shown = summary["failures"][: settings().pipeline.suite_failures_shown]
    failing = "; ".join(shown) or "none"
    coverage = f"coverage {summary['coverage']:.1f}% (floor {floor:.0f}%)"
    return f"TESTS RED: missing kinds {missing} · {coverage} · failing {failing}"


def _kind_line(kind: str, tally: KindTally) -> str:
    width = settings().pipeline.kind_column_width
    counts = f"{tally['passed']} passed · {tally['failed']} failed · {tally['skipped']} skipped"
    return f"  {kind:<{width}} {counts}"


def _kind_lines(summary: SuiteSummary) -> list[str]:
    tallies = summary["kinds"]
    return [_kind_line(kind, tallies[kind]) for kind in sorted(tallies)]


def _heading(suite: SuiteResult) -> str:
    summary = suite["summary"]
    floor = settings().testing.day_coverage_floor
    fix_rounds = f"{suite['fix_rounds']} of {settings().testing.fix_rounds} fix round(s)"
    verdict = suite["status"].upper()
    return f"Tests: {verdict} after {fix_rounds} · coverage {summary['coverage']:.1f}% (floor {floor:.0f}%)"


def section_lines(suite: SuiteResult) -> list[str]:
    """E-mail section: verdict, per-kind tallies, what is missing or failing, time and cost."""
    status = suite["status"]
    if status is SuiteStatus.SKIPPED:
        return [f"Tests: not run ({suite['reason']})\n"]
    lines = [_heading(suite), *_kind_lines(suite["summary"])]
    if status is SuiteStatus.RED:
        lines.append(f"  {red_digest(suite)}")
        if suite["reason"]:
            lines.append(f"  Reason: {suite['reason']}")
        lines.append("  NOT published: a day goes to GitHub only with a green suite.")
    cost = suite["cost"]
    plan_cost, impl_cost = cost[Role.TEST_PLAN], cost[Role.TEST_IMPLEMENT]
    lines.append(
        f"  took {metrics.format_duration(suite['seconds'])} · {suite['turns']} Claude turns · "
        f"cost: test plan (Opus) ${plan_cost:.2f} + test implement (Sonnet) ${impl_cost:.2f}\n"
    )
    return lines
