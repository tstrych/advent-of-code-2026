"""The per-day review loop, run once the test suite is green: verify → review → fix, then verify again.

Each round the runner runs the whole gate (`run_gate`) and a fresh, read-only reviewer session (`review_model`)
that answers with a ReviewReport. Round 1 reviews the whole day (config/prompts/review.md); later rounds review only
the fixer's diff against the previous findings (config/prompts/review_followup.md), so the loop converges. An
unreadable answer gets one retry in the same session, then counts as the finding "review output unreadable".
Unless the gate is green and there are no findings, a separate fixer (`impl_model`, one session across rounds,
config/prompts/review_fix.md) fixes or rejects each finding, and the next round verifies its work. After
`review_rounds` fix rounds the review stays OPEN and the day is not published. Every Claude run goes to the ledger
under the REVIEW / FIX roles.
"""

from __future__ import annotations

from collections.abc import Callable

from config.sections.automation import PipelineSettings
from config.settings import prompt
from lib.records import Record
from tools.pipeline.accounting.spend import Phase, Role
from tools.pipeline.headless import ClaudeRun, NewSession, Session, claude, continued
from tools.pipeline.journal import log
from tools.pipeline.ledger import RunLedger, RunMode, RunStart
from tools.pipeline.review.findings import (
    Finding,
    accepted_rejections,
    is_readable_review,
    numbered,
    rejected_notes,
    review_findings,
)
from tools.pipeline.review.gate import GateRun, day_changes, run_gate
from tools.pipeline.review.outcome import ReviewOutcome, ReviewRound, ReviewStatus, skipped_review
from tools.pipeline.review.snapshot import Snapshot, day_snapshot, fix_diff
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.pipeline.suite.reason import Because, PhaseReason, Unexplained

type Ask = Callable[[str, Session, str, PipelineSettings], ClaudeRun]
type RunGate = Callable[[int], GateRun]
type ReadChanges = Callable[[int], str]
type TakeSnapshot = Callable[[int], Snapshot]


class ReviewAgents(Record):
    """What the loop calls out to: headless Claude, the gate and the day's diff (fakes in tests)."""

    ask: Ask = claude
    run_gate: RunGate = run_gate
    read_changes: ReadChanges = day_changes
    snapshot: TakeSnapshot = day_snapshot


class WholeDay(Record):
    """Round 1: the reviewer reads the day's changes and new files in full."""


class FixerChange(Record):
    """Later rounds: the previous round's findings and the diff of the fix that answered them."""

    findings: tuple[Finding, ...]
    diff: str


type ReviewScope = WholeDay | FixerChange


def review_instruction(day: int, scope: ReviewScope, rejected: str, read_changes: ReadChanges) -> str:
    """The reviewer's prompt: the whole day in round 1, only the fixer's change after that."""
    match scope:
        case WholeDay():
            return prompt("review").format(day=day, changes=read_changes(day), rejected=rejected)
        case FixerChange(findings=findings, diff=diff):
            listed = "\n".join(f"- {finding.describe()}" for finding in findings) or "- none (the gate was red)"
            return prompt("review_followup").format(day=day, findings=listed, rejected=rejected, diff=diff)


def reviewer_settings(pipeline: PipelineSettings) -> PipelineSettings:
    """The pipeline settings narrowed for the reviewer: it may read and search, never edit or run commands."""
    denied = (*pipeline.denied_tools, *pipeline.review_denied_tools)
    return pipeline.model_copy(update={"allowed_tools": pipeline.review_tools, "denied_tools": denied})


class ReviewPhase:
    """Verify → review → fix rounds for one day with a green suite."""

    def __init__(self, day: int, pipeline: PipelineSettings, agents: ReviewAgents) -> None:
        """Set up a fresh ledger and fixer session for the day's review loop, run by `agents`."""
        self.day = day
        self._pipeline = pipeline
        self._agents = agents
        self._fixer_session: Session = NewSession()
        self._ledger = RunLedger()
        self._rounds: list[ReviewRound] = []
        self._rejected: list[str] = []
        self._scope: ReviewScope = WholeDay()

    def run(self) -> ReviewOutcome:
        """Check, then fix and check again while not clean and fix rounds remain."""
        current = self._check(1)
        while not current.clean and current.round_number <= self._pipeline.review_rounds:
            fixer = self._fix(current)
            if fixer.gave_up:
                return self._finish(Because(text=f"the fixer gave up: {fixer.reply[: self._pipeline.excerpt_chars]}"))
            current = self._check(current.round_number + 1)
        self._rounds.append(current)
        return self._finish(Unexplained())

    def _check(self, round_number: int) -> ReviewRound:
        gate = self._agents.run_gate(self.day)
        findings = self._review(round_number)
        log(f"day{self.day:02d} review round {round_number}: gate green={gate.green}, {len(findings)} finding(s)")
        return ReviewRound(round_number=round_number, gate=gate, findings=findings)

    def _review(self, round_number: int) -> tuple[Finding, ...]:
        rejected = "\n".join(f"- {line}" for line in self._rejected) or "- none"
        instruction = review_instruction(self.day, self._scope, rejected, self._agents.read_changes)
        reply = self._ask(instruction, NewSession(), round_number, Role.REVIEW)
        if not is_readable_review(reply.reply):
            session = continued(NewSession(), reply.session)
            reply = self._ask(prompt("review_retry"), session, round_number, Role.REVIEW)
        return review_findings(reply.reply, self._pipeline.excerpt_chars)

    def _fix(self, current: ReviewRound) -> ClaudeRun:
        """One fixer turn on the round's gate failure and findings; records the round with its rejections."""
        gate = "green" if current.gate.green else f"RED, output tail:\n{current.gate.output}"
        findings = numbered(current.findings)
        instruction = prompt("review_fix").format(day=self.day, gate=gate, findings=findings)
        before = self._agents.snapshot(self.day)
        reply = self._ask(instruction, self._fixer_session, current.round_number, Role.FIX)
        self._scope = FixerChange(
            findings=current.findings,
            diff=fix_diff(before, self._agents.snapshot(self.day)),
        )
        self._fixer_session = continued(self._fixer_session, reply.session)
        rejections = accepted_rejections(reply.reply, current.findings)
        self._rejected.extend(rejected_notes(current.findings, rejections))
        self._rounds.append(
            ReviewRound(
                round_number=current.round_number, gate=current.gate, findings=current.findings, rejected=rejections
            )
        )
        return reply

    def _ask(self, instruction: str, session: Session, round_number: int, role: Role) -> ClaudeRun:
        """One headless run, logged and recorded; the reviewer runs read-only with the review model."""
        reviewing = role is Role.REVIEW
        model = self._pipeline.review_model if reviewing else self._pipeline.impl_model
        pipeline = reviewer_settings(self._pipeline) if reviewing else self._pipeline
        log(f"day{self.day:02d} review round {round_number}: {role} ({model})")
        start = RunStart.now(Phase.REVIEW, round_number, role, model)
        reply = self._agents.ask(instruction, session, model, pipeline)
        self._ledger.add_run(reply, start)
        return reply

    def _finish(self, reason: PhaseReason) -> ReviewOutcome:
        status = ReviewStatus.CLEAN if self._rounds[-1].clean else ReviewStatus.OPEN
        log(" ".join((f"day{self.day:02d} review {status}", *reason.texts)))
        return ReviewOutcome(
            status=status,
            reason=reason,
            rounds=tuple(self._rounds),
            spend=self._ledger.spend(),
        )


def review_for(
    day: int, pipeline: PipelineSettings, suite: SuiteOutcome, mode: RunMode, agents: ReviewAgents
) -> ReviewOutcome:
    """Run the review loop after a submit or re-run with a green suite; skip it on dry runs and unpublished suites."""
    if mode is RunMode.DRY:
        return skipped_review("dry run")
    if suite.status is not SuiteStatus.GREEN:
        return skipped_review(f"tests {suite.status}")
    return ReviewPhase(day, pipeline, agents).run()
