"""The per-day review loop, run once the test suite is green: verify → review → fix, then verify again.

Each round the runner runs the whole gate (`run_gate`) and a fresh, read-only reviewer session (`review_model`,
config/prompts/review.md) that answers with a ReviewReport. An unreadable answer gets one retry in the same session,
then counts as the finding "review output unreadable". Unless the gate is green and there are no findings, a
separate fixer (`impl_model`, one session across rounds, config/prompts/review_fix.md) fixes or rejects each finding,
and the next round verifies its work. After `review_rounds` fix rounds the review stays OPEN and the day is not
published. Every Claude run goes to the ledger under the REVIEW / FIX roles.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from pydantic import ValidationError

from config.sections.automation import PipelineSettings
from config.settings import prompt
from tools.pipeline.accounting.spend import Phase, Role
from tools.pipeline.headless import ClaudeRun, NewSession, Session, claude, continued
from tools.pipeline.journal import log
from tools.pipeline.ledger import RunLedger, RunMode, RunStart
from tools.pipeline.review.findings import (
    Finding,
    Rejection,
    is_readable_review,
    numbered,
    read_fix_reply,
    review_findings,
)
from tools.pipeline.review.gate import GateRun, day_changes, run_gate
from tools.pipeline.review.outcome import ReviewOutcome, ReviewRound, ReviewStatus, skipped_review
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.pipeline.suite.reason import Because, PhaseReason, Unexplained

type Ask = Callable[[str, Session, str, PipelineSettings], ClaudeRun]
type RunGate = Callable[[int], GateRun]
type ReadChanges = Callable[[int], str]


@dataclass(frozen=True)
class ReviewAgents:
    """What the loop calls out to: headless Claude, the gate and the day's diff (fakes in tests)."""

    ask: Ask = claude
    run_gate: RunGate = run_gate
    read_changes: ReadChanges = day_changes


def reviewer_settings(pipeline: PipelineSettings) -> PipelineSettings:
    """The pipeline settings narrowed for the reviewer: it may read and search, never edit or run commands."""
    denied = (*pipeline.denied_tools, *pipeline.review_denied_tools)
    return pipeline.model_copy(update={"allowed_tools": pipeline.review_tools, "denied_tools": denied})


def accepted_rejections(reply: str, findings: tuple[Finding, ...]) -> tuple[Rejection, ...]:
    """The fixer's rejections that name one of `findings`; none when its reply holds no readable FixReply."""
    try:
        rejected = read_fix_reply(reply).rejected
    except ValidationError:
        return ()
    return tuple(rejection for rejection in rejected if 1 <= rejection.finding <= len(findings))


def rejected_notes(findings: tuple[Finding, ...], rejections: tuple[Rejection, ...]) -> list[str]:
    """Each rejected finding with the fixer's reason, for the next reviewer."""
    notes = []
    for rejection in rejections:
        finding = findings[rejection.finding - 1]
        notes.append(f"{finding.describe()} (rejected: {rejection.reason})")
    return notes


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

    def run(self) -> ReviewOutcome:
        """Check, then fix and check again while not clean and fix rounds remain."""
        current = self._check(1)
        while not current.clean and current.round_number <= self._pipeline.review_rounds:
            fixer = self._fix(current)
            if fixer.gave_up:
                return self._finish(Because(f"the fixer gave up: {fixer.reply[: self._pipeline.excerpt_chars]}"))
            current = self._check(current.round_number + 1)
        self._rounds.append(current)
        return self._finish(Unexplained())

    def _check(self, round_number: int) -> ReviewRound:
        gate = self._agents.run_gate(self.day)
        findings = self._review(round_number)
        log(f"day{self.day:02d} review round {round_number}: gate green={gate.green}, {len(findings)} finding(s)")
        return ReviewRound(round_number, gate, findings)

    def _review(self, round_number: int) -> tuple[Finding, ...]:
        rejected = "\n".join(f"- {line}" for line in self._rejected) or "- none"
        changes = self._agents.read_changes(self.day)
        instruction = prompt("review").format(day=self.day, changes=changes, rejected=rejected)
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
        reply = self._ask(instruction, self._fixer_session, current.round_number, Role.FIX)
        self._fixer_session = continued(self._fixer_session, reply.session)
        rejections = accepted_rejections(reply.reply, current.findings)
        self._rejected.extend(rejected_notes(current.findings, rejections))
        self._rounds.append(ReviewRound(current.round_number, current.gate, current.findings, rejections))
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
        return ReviewOutcome(status, reason, tuple(self._rounds), self._ledger.spend())


def review_for(
    day: int, pipeline: PipelineSettings, suite: SuiteOutcome, mode: RunMode, agents: ReviewAgents
) -> ReviewOutcome:
    """Run the review loop after a submit or re-run with a green suite; skip it on dry runs and unpublished suites."""
    if mode is RunMode.DRY:
        return skipped_review("dry run")
    if suite.status is not SuiteStatus.GREEN:
        return skipped_review(f"tests {suite.status}")
    return ReviewPhase(day, pipeline, agents).run()
