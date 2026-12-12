"""The review loop's outcome and how the report shows it: findings per round, fixed, rejected and open.

A review is CLEAN when the gate is green and the reviewer found nothing; OPEN when the rounds ran out first (the day
is then not published, like a red suite). A loop that never ran (dry run, tests not green) is SKIPPED.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from config.settings import settings
from lib.records import Record
from tools.pipeline import metrics
from tools.pipeline.accounting.spend import Role, Spend
from tools.pipeline.review.findings import Finding, Rejection
from tools.pipeline.review.gate import GateRun
from tools.pipeline.suite.reason import Because, PhaseReason, not_run_line


class ReviewStatus(StrEnum):
    """Whether the review loop lets the day be published."""

    CLEAN = "clean"
    OPEN = "open"
    SKIPPED = "skipped"


class ReviewRound(Record):
    """One verify + review pass, and what the fixer rejected afterwards (empty when no fix followed)."""

    round_number: int
    gate: GateRun
    findings: tuple[Finding, ...]
    rejected: tuple[Rejection, ...] = ()

    @property
    def clean(self) -> bool:
        """The gate is green and the reviewer found nothing."""
        return self.gate.green and not self.findings


class ReviewOutcome(Record):
    """Outcome of one day's review loop: every round plus what the loop spent."""

    status: ReviewStatus
    reason: PhaseReason
    rounds: tuple[ReviewRound, ...] = ()
    spend: Spend = Field(default_factory=Spend)

    @property
    def last_gate(self) -> GateRun:
        """The last round's gate run (a red, empty one before any round ran)."""
        return self.rounds[-1].gate if self.rounds else GateRun(green=False, output="")

    @property
    def open_findings(self) -> tuple[Finding, ...]:
        """The last round's findings when the loop ended unclean."""
        if self.status is not ReviewStatus.OPEN or not self.rounds:
            return ()
        return self.rounds[-1].findings


def skipped_review(reason: str) -> ReviewOutcome:
    """The loop did not run: nothing spent, no rounds."""
    return ReviewOutcome(status=ReviewStatus.SKIPPED, reason=Because(text=reason))


def review_subject_tags(review: ReviewOutcome) -> tuple[str, ...]:
    """The subject's review part: "review clean" or "REVIEW OPEN"; none when the loop was skipped."""
    match review.status:
        case ReviewStatus.CLEAN:
            return ("review clean",)
        case ReviewStatus.OPEN:
            return ("REVIEW OPEN",)
        case ReviewStatus.SKIPPED:
            return ()


def review_open_digest(review: ReviewOutcome) -> str:
    """One line for an open review: gate state and how many findings are left."""
    gate = "green" if review.last_gate.green else "RED"
    return f"REVIEW OPEN: gate {gate} · {len(review.open_findings)} open finding(s)"


def _round_lines(review_round: ReviewRound) -> list[str]:
    shown = settings().pipeline.findings_shown
    gate = "green" if review_round.gate.green else "RED"
    lines = [f"  Round {review_round.round_number}: gate {gate} · {len(review_round.findings)} finding(s)"]
    lines.extend(f"    - {finding.describe()}" for finding in review_round.findings[:shown])
    rejected = {rejection.finding: rejection.reason for rejection in review_round.rejected}
    if review_round.rejected:
        fixed = len(review_round.findings) - len(rejected)
        lines.append(f"    fixed {fixed} · rejected {len(rejected)}")
        ordered = sorted(rejected.items())
        lines.extend(f"    rejected #{number}: {reason}" for number, reason in ordered)
    return lines


def _open_lines(review: ReviewOutcome) -> list[str]:
    last_gate = review.last_gate
    lines = [f"  {review_open_digest(review)}"]
    if not last_gate.green:
        lines.append(f"  Gate output (tail): {last_gate.output[-settings().pipeline.excerpt_chars :]}")
    lines.extend(f"  open: {finding.describe()}" for finding in review.open_findings)
    lines.extend(f"  Reason: {text}" for text in review.reason.texts)
    lines.append("  NOT published: a day goes to GitHub only with a clean review.")
    return lines


def review_section_lines(review: ReviewOutcome) -> list[str]:
    """E-mail section: verdict, findings per round, fixed and rejected, what is still open, time and cost."""
    if review.status is ReviewStatus.SKIPPED:
        return [f"{not_run_line('Review', review.reason)}\n"]
    fix_rounds = max(len(review.rounds) - 1, 0)
    lines = [f"Review: {review.status.upper()} after {fix_rounds} of {settings().pipeline.review_rounds} fix round(s)"]
    for review_round in review.rounds:
        lines.extend(_round_lines(review_round))
    if review.status is ReviewStatus.OPEN:
        lines.extend(_open_lines(review))
    cost = review.spend.cost
    lines.append(
        f"  took {metrics.format_elapsed(review.spend.seconds)} · {review.spend.turns} Claude turns · "
        f"cost: review ${cost[Role.REVIEW]:.2f} + fix ${cost[Role.FIX]:.2f}\n"
    )
    return lines
