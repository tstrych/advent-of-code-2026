"""The per-day test phase, run once both parts are solved: test plan → tests → aoc-test → fix rounds.

Opus writes the `## Test plan` (`test_plan_command`), Sonnet writes the tests (`test_command`), then the runner
itself runs `aoc-test N`. While the suite is red, Sonnet gets up to `settings().testing.fix_rounds` more turns in
the same session with the failure summary (config/prompts/test_fix.md). A writer that replies STUCK (the plan asks
for something false) sends it to Opus, up to `settings().testing.replan_rounds` times: Opus checks the claim with
evidence, corrects the test plan or explains (config/prompts/test_replan.md), and the writer continues from that
reply (config/prompts/test_replanned.md); Opus finding a solution bug ends the phase red. Every run goes to the
ledger, so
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


def fix_prompt(day: int, summary: SuiteSummary) -> str:
    """The writer's turn on a red suite: missing kinds, coverage against the floor, the failing tests."""
    return prompt("test_fix").format(
        day=day,
        missing=", ".join(missing_kinds(summary)) or "none",
        coverage=summary["coverage"],
        floor=settings().testing.day_coverage_floor,
        failures="\n".join(f"- {failure}" for failure in summary["failures"]) or "- none",
    )


def replan_prompt(day: int, stuck: str) -> str:
    """The planner's turn on the writer's STUCK: judge it with evidence, correct the plan, or uphold it."""
    return prompt("test_replan").format(day=day, stuck=stuck)


def replanned_prompt(day: int, planner_reply: str) -> str:
    """The writer's turn after the planner's verdict, in the writer's own session."""
    return prompt("test_replanned").format(day=day, planner_reply=planner_reply)


@dataclass(frozen=True)
class WriterTurns:
    """How many fix rounds and STUCK replans the test writer has had."""

    fix_round: int = 0
    replans: int = 0

    @property
    def round_number(self) -> int:
        """The round shown in the journal and the ledger: the first writer turn is round 1."""
        return self.fix_round + self.replans + 1

    def another(self, summary: SuiteSummary, written: ClaudeRun) -> bool:
        """A STUCK writer goes to the planner while replans remain; a red suite gets a fix round while they remain."""
        testing = settings().testing
        if written.gave_up:
            return self.replans < testing.replan_rounds
        return not passes(summary) and self.fix_round < testing.fix_rounds

    def after(self, written: ClaudeRun) -> WriterTurns:
        """The count once the turn that `written` asks for is taken."""
        if written.gave_up:
            return WriterTurns(self.fix_round, self.replans + 1)
        return WriterTurns(self.fix_round + 1, self.replans)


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
            return self._finish(empty_summary(reason), WriterTurns(), Because(reason), MutationReport.none())
        written = self._ask(self._pipeline.test_command.format(day=self.day), 1, Role.TEST_IMPLEMENT)
        summary = self._agents.run_suite(self.day)
        turns = WriterTurns()
        while turns.another(summary, written):
            turns = turns.after(written)
            next_turn = self._writer_turn(written, summary, turns)
            if isinstance(next_turn, Because):
                return self._finish(summary, turns, next_turn, MutationReport.none())
            written = next_turn
            summary = self._agents.run_suite(self.day)
        if written.gave_up:
            gave_up = Because(f"the test writer gave up: {self._excerpt(written)}")
            return self._finish(summary, turns, gave_up, MutationReport.none())
        if not passes(summary):
            return self._finish(summary, turns, Unexplained(), MutationReport.none())
        return self._mutation_round(summary, turns)

    def _writer_turn(self, written: ClaudeRun, summary: SuiteSummary, turns: WriterTurns) -> ClaudeRun | Because:
        """A fix round for a red suite; for a STUCK writer, Opus's verdict and then the writer's turn on it."""
        if not written.gave_up:
            return self._ask(fix_prompt(self.day, summary), turns.round_number, Role.TEST_IMPLEMENT)
        log(f"day{self.day:02d} tests round {turns.round_number}: writer STUCK, the test planner checks the plan")
        replan_instruction = replan_prompt(self.day, self._excerpt(written))
        planner_reply = self._ask(replan_instruction, turns.round_number, Role.TEST_PLAN)
        verdict, _, _ = planner_reply.reply.partition("\n")
        log(f"day{self.day:02d} tests round {turns.round_number}: planner verdict: {verdict}")
        if planner_reply.gave_up:
            return Because(f"the test planner upheld the writer's STUCK: {self._excerpt(planner_reply)}")
        replanned_instruction = replanned_prompt(self.day, self._excerpt(planner_reply))
        return self._ask(replanned_instruction, turns.round_number, Role.TEST_IMPLEMENT)

    def _mutation_round(self, summary: SuiteSummary, turns: WriterTurns) -> SuiteOutcome:
        """Mutation-test the green suite; when too few mutants are caught, one more writer turn to strengthen it."""
        mutation = self._agents.run_mutation(self.day)
        if mutation.strong:
            return self._finish(summary, turns, Unexplained(), mutation)
        strengthened = WriterTurns(turns.fix_round + 1, turns.replans)
        self._ask(mutants_prompt(self.day, mutation), strengthened.round_number, Role.TEST_IMPLEMENT)
        summary = self._agents.run_suite(self.day)
        if passes(summary):
            mutation = self._agents.run_mutation(self.day)
        return self._finish(summary, strengthened, Unexplained(), mutation)

    def _excerpt(self, reply: ClaudeRun) -> str:
        return reply.reply[: self._pipeline.excerpt_chars]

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
        self, summary: SuiteSummary, turns: WriterTurns, reason: PhaseReason, mutation: MutationReport
    ) -> SuiteOutcome:
        status = SuiteStatus.GREEN if passes(summary) and mutation.strong else SuiteStatus.RED
        log(" ".join((f"day{self.day:02d} tests {status}", *reason.texts)))
        spend = self._ledger.spend()
        return SuiteOutcome(status, reason, summary, turns.fix_round, spend, mutation, turns.replans)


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
