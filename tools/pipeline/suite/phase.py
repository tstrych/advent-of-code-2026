"""The per-day test phase, run once both parts are solved: test plan → tests → aoc-test → fix rounds.

Opus writes the `## Test plan` (`test_plan_command`), Sonnet writes the tests (`test_command`), then the runner
itself runs `aoc-test N`. While the suite is red, Sonnet gets up to `settings().testing.fix_rounds` more turns in
the same session with the failure summary (config/prompts/test_fix.md). Every Claude run goes to the ledger, so
its cost, tokens and agent-log record land under the TEST_PLAN / TEST_IMPLEMENT roles.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from config.sections.automation import PipelineSettings
from config.settings import prompt, settings
from tools.answers import Part
from tools.kinds import SuiteSummary, missing_kinds
from tools.pipeline.accounting.spend import Phase, Role
from tools.pipeline.headless import ClaudeRun, NewSession, Session, claude, continued
from tools.pipeline.journal import log
from tools.pipeline.ledger import PartOutcome, RunLedger, RunMode, RunStart, Stuck
from tools.pipeline.suite.aoc_test import run_aoc_test
from tools.pipeline.suite.mutation import MutationReport, mutate_day
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus, empty_summary, passes, skipped_suite
from tools.pipeline.suite.reason import Because, PhaseReason, Unexplained

type Ask = Callable[[str, Session, str, PipelineSettings], ClaudeRun]
type RunSuite = Callable[[int], SuiteSummary]
type RunMutation = Callable[[int], MutationReport]


def mutants_prompt(day: int, mutation: MutationReport) -> str:
    """The writer's turn after too few mutants were caught: the score, the floor and the first survivors."""
    shown = mutation.survivors[: settings().testing.mutation_survivors_shown]
    return prompt("test_mutants").format(
        day=day,
        caught=mutation.caught,
        total=mutation.total,
        score=mutation.score,
        floor=settings().testing.day_mutation_floor,
        survivors="\n".join(f"- {name}" for name in shown) or "- none listed",
    )


@dataclass(frozen=True)
class SuiteAgents:
    """What the phase calls out to: the headless Claude runner, aoc-test and aoc-mutate (fakes in tests)."""

    ask: Ask = claude
    run_suite: RunSuite = run_aoc_test
    run_mutation: RunMutation = mutate_day


class SuitePhase:
    """Test plan → tests → aoc-test → fix rounds for one solved day."""

    def __init__(self, day: int, pipeline: PipelineSettings, agents: SuiteAgents) -> None:
        """Set up a fresh ledger for the day's test phase, run by `agents`."""
        self.day = day
        self._pipeline = pipeline
        self._agents = agents
        self._session: Session = NewSession()
        self._ledger = RunLedger()

    def run(self) -> SuiteOutcome:
        """Plan and write the tests, then fix them while red and fix rounds remain."""
        planned = self._ask(self._pipeline.test_plan_command.format(day=self.day), 1, Role.TEST_PLAN)
        if planned.gave_up:
            reason = f"the test planner ({self._pipeline.plan_model}) couldn't plan the tests: {self._excerpt(planned)}"
            return self._finish(empty_summary(reason), 0, Because(reason), MutationReport.none())
        written = self._ask(self._pipeline.test_command.format(day=self.day), 1, Role.TEST_IMPLEMENT)
        summary = self._agents.run_suite(self.day)
        fix_round = 0
        while not passes(summary) and not written.gave_up and fix_round < settings().testing.fix_rounds:
            fix_round += 1
            written = self._ask(self._fix_prompt(summary), fix_round + 1, Role.TEST_IMPLEMENT)
            summary = self._agents.run_suite(self.day)
        if written.gave_up:
            gave_up = Because(f"the test writer gave up: {self._excerpt(written)}")
            return self._finish(summary, fix_round, gave_up, MutationReport.none())
        if not passes(summary):
            return self._finish(summary, fix_round, Unexplained(), MutationReport.none())
        return self._mutation_round(summary, fix_round)

    def _mutation_round(self, summary: SuiteSummary, fix_round: int) -> SuiteOutcome:
        """Mutation-test the green suite; when too few mutants are caught, one more writer turn to strengthen it."""
        mutation = self._agents.run_mutation(self.day)
        if mutation.strong:
            return self._finish(summary, fix_round, Unexplained(), mutation)
        self._ask(mutants_prompt(self.day, mutation), fix_round + 2, Role.TEST_IMPLEMENT)
        summary = self._agents.run_suite(self.day)
        if passes(summary):
            mutation = self._agents.run_mutation(self.day)
        return self._finish(summary, fix_round + 1, Unexplained(), mutation)

    def _excerpt(self, reply: ClaudeRun) -> str:
        return reply.reply[: self._pipeline.excerpt_chars]

    def _fix_prompt(self, summary: SuiteSummary) -> str:
        return prompt("test_fix").format(
            day=self.day,
            missing=", ".join(missing_kinds(summary)) or "none",
            coverage=summary["coverage"],
            floor=settings().testing.day_coverage_floor,
            failures="\n".join(f"- {failure}" for failure in summary["failures"]) or "- none",
        )

    def _ask(self, instruction: str, round_number: int, role: Role) -> ClaudeRun:
        """One headless run, logged and recorded; the test writer keeps one session across its fix rounds."""
        writer = role is Role.TEST_IMPLEMENT
        model = self._pipeline.impl_model if writer else self._pipeline.plan_model
        log(f"day{self.day:02d} tests round {round_number}: {role} ({model})")
        start = RunStart.now(Phase.TESTS, round_number, role, model)
        reply = self._agents.ask(instruction, self._session if writer else NewSession(), model, self._pipeline)
        if writer:
            self._session = continued(self._session, reply.session)
        self._ledger.add_run(reply, start)
        return reply

    def _finish(
        self, summary: SuiteSummary, fix_rounds: int, reason: PhaseReason, mutation: MutationReport
    ) -> SuiteOutcome:
        status = SuiteStatus.GREEN if passes(summary) and mutation.strong else SuiteStatus.RED
        log(" ".join((f"day{self.day:02d} tests {status}", *reason.texts)))
        return SuiteOutcome(status, reason, summary, fix_rounds, self._ledger.spend(), mutation)


def suite_for(
    day: int, pipeline: PipelineSettings, outcomes: dict[Part, PartOutcome], mode: RunMode, agents: SuiteAgents
) -> SuiteOutcome:
    """Run the test phase after a submit or re-run whose parts are all solved; skip it on dry runs and stuck parts."""
    if mode is RunMode.DRY:
        return skipped_suite("dry run")
    stuck = [part for part, outcome in outcomes.items() if isinstance(outcome, Stuck)]
    if stuck:
        return skipped_suite(f"part {stuck[0]} is stuck")
    return SuitePhase(day, pipeline, agents).run()
