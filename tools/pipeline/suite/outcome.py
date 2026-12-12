"""The test phase's outcome and how the report shows it: per-kind tallies, coverage and the verdict.

A suite is GREEN only when `advent-of-code-test N` passed, every required kind has a passing test and coverage reaches
the floor; anything else is RED, and a red day is not published. A phase that never ran (dry run, stuck part) is SKIPPED
and does not block publishing.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from config.settings import settings
from lib.records import Record
from tools.kinds import KindTally, SuiteSummary, missing_kinds
from tools.pipeline import metrics
from tools.pipeline.accounting.spend import Role, Spend
from tools.pipeline.suite.mutation import MutationReport
from tools.pipeline.suite.reason import Because, PhaseReason, not_run_line


class SuiteStatus(StrEnum):
    """Whether the day's test suite gates publishing."""

    GREEN = "green"
    RED = "red"
    SKIPPED = "skipped"


class SuiteOutcome(Record):
    """Outcome of one day's test phase: the last advent-of-code-test summary plus what the phase spent."""

    status: SuiteStatus
    reason: PhaseReason
    summary: SuiteSummary
    fix_rounds: int = 0
    spend: Spend = Field(default_factory=Spend)
    mutation: MutationReport = Field(default_factory=MutationReport.none)
    replans: int = 0


def empty_summary(*failures: str) -> SuiteSummary:
    """A red summary for a run that produced none; `failures` say why (none for a phase that never ran)."""
    return {"green": False, "kinds": {}, "coverage": 0, "failures": list(failures)}


def passes(summary: SuiteSummary) -> bool:
    """Green, every required kind present and coverage at or above the day floor."""
    floor = settings().testing.day_coverage_floor
    return summary["green"] and not missing_kinds(summary) and summary["coverage"] >= floor


def skipped_suite(reason: str) -> SuiteOutcome:
    """The phase did not run (dry run, stuck part): nothing spent, no summary."""
    return SuiteOutcome(status=SuiteStatus.SKIPPED, reason=Because(text=reason), summary=empty_summary())


def passed_count(summary: SuiteSummary) -> int:
    """Tests that passed, all kinds together."""
    return sum(tally["passed"] for tally in summary["kinds"].values())


def suite_subject_tags(suite: SuiteOutcome) -> tuple[str, ...]:
    """The subject's tests part: "tests 23✓" or "TESTS RED"; none when the phase was skipped."""
    match suite.status:
        case SuiteStatus.GREEN:
            return (f"tests {passed_count(suite.summary)}✓",)
        case SuiteStatus.RED:
            return ("TESTS RED",)
        case SuiteStatus.SKIPPED:
            return ()


def red_digest(suite: SuiteOutcome) -> str:
    """One line for a red suite: missing kinds, coverage against the floor and the first failing ids."""
    summary = suite.summary
    missing = ", ".join(missing_kinds(summary)) or "none"
    floor = settings().testing.day_coverage_floor
    shown = summary["failures"][: settings().pipeline.suite_failures_shown]
    failing = "; ".join(shown) or "none"
    coverage = f"coverage {summary['coverage']:.1f}% (floor {floor:.0f}%)"
    return f"TESTS RED: missing kinds {missing} · {coverage} · {suite.mutation.text()} · failing {failing}"


def _kind_line(kind: str, tally: KindTally) -> str:
    width = settings().formats.kind_column_width
    counts = f"{tally['passed']} passed · {tally['failed']} failed · {tally['skipped']} skipped"
    return f"  {kind:<{width}} {counts}"


def _kind_lines(summary: SuiteSummary) -> list[str]:
    tallies = summary["kinds"]
    return [_kind_line(kind, tallies[kind]) for kind in sorted(tallies)]


def _heading(suite: SuiteOutcome) -> str:
    summary = suite.summary
    floor = settings().testing.day_coverage_floor
    fix_rounds = f"{suite.fix_rounds} of {settings().testing.fix_rounds} fix round(s)"
    verdict = suite.status.upper()
    coverage = f"coverage {summary['coverage']:.1f}% (floor {floor:.0f}%)"
    replans = f" · writer STUCK sent to the test planner {suite.replans}x" if suite.replans else ""
    return f"Tests: {verdict} after {fix_rounds}{replans} · {coverage} · {suite.mutation.text()}"


def suite_section_lines(suite: SuiteOutcome) -> list[str]:
    """E-mail section: verdict, per-kind tallies, what is missing or failing, time and cost."""
    status = suite.status
    if status is SuiteStatus.SKIPPED:
        return [f"{not_run_line('Tests', suite.reason)}\n"]
    lines = [_heading(suite), *_kind_lines(suite.summary)]
    if status is SuiteStatus.RED:
        lines.append(f"  {red_digest(suite)}")
        lines.extend(f"  Reason: {text}" for text in suite.reason.texts)
        lines.append("  NOT published: a day goes to GitHub only with a green suite.")
    cost = suite.spend.cost
    plan_cost, impl_cost = cost[Role.TEST_PLAN], cost[Role.TEST_IMPLEMENT]
    pipeline = settings().pipeline
    lines.append(
        f"  took {metrics.format_elapsed(suite.spend.seconds)} · {suite.spend.turns} Claude turns · "
        f"cost: test plan ({pipeline.plan_model}) ${plan_cost:.2f} + "
        f"test implement ({pipeline.impl_model}) ${impl_cost:.2f}\n"
    )
    return lines
