"""The per-day test phase, run once both parts are solved: test plan → tests → advent-of-code-test → fix rounds.

Opus writes the `## Test plan` (`test_plan_command`), Sonnet writes the tests (`test_command`), then the runner itself
runs `advent-of-code-test N`. While the suite is red, Sonnet gets up to `settings().testing.fix_rounds` more turns in
the same session with the failure summary (config/prompts/test_fix.md). A writer that replies STUCK goes to Opus, up to
`settings().testing.replan_rounds` times (config/prompts/test_replan.md): Opus corrects the test plan or explains it,
and the writer continues from that reply. When Opus confirms a solution bug instead, the implementer gets one fix turn
(config/prompts/test_solution_bug.md, tools.pipeline.suite.repair): `advent-of-code-check` must still give the accepted
answers, otherwise the solution is restored and the phase ends red. Every run goes to the ledger, so its cost, tokens
and agent-log record land under the TEST_PLAN / TEST_IMPLEMENT / IMPLEMENT roles.
"""

from __future__ import annotations

from config.sections.automation import PipelineSettings
from tools.answers import Part
from tools.kinds import SuiteSummary
from tools.pipeline.accounting.spend import Phase, Role
from tools.pipeline.headless import ClaudeRun, NewSession, Session, continued
from tools.pipeline.journal import log
from tools.pipeline.ledger import PartOutcome, RunLedger, RunMode, RunStart, Stuck
from tools.pipeline.suite.instructions import (
    fix_prompt,
    mutants_prompt,
    repair_prompt,
    repaired_prompt,
    replan_prompt,
    replanned_prompt,
)
from tools.pipeline.suite.mutation import MutationReport
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus, empty_summary, passes, skipped_suite
from tools.pipeline.suite.reason import Because, PhaseReason, Unexplained
from tools.pipeline.suite.repair import SolutionSnapshot, is_solution_bug
from tools.pipeline.suite.turns import SuiteAgents, WriterTurns


def excerpt(reply: ClaudeRun, pipeline: PipelineSettings) -> str:
    """The start of an agent's reply, as much as reports and prompts quote."""
    return reply.reply[: pipeline.excerpt_chars]


class SuitePhase:
    """Test plan → tests → advent-of-code-test → fix rounds for one solved day."""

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
            planner = self._pipeline.plan_model
            reason = f"the test planner ({planner}) couldn't plan the tests: {excerpt(planned, self._pipeline)}"
            return self._finish(empty_summary(reason), WriterTurns(), Because(text=reason), MutationReport.none())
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
            gave_up = Because(text=f"the test writer gave up: {excerpt(written, self._pipeline)}")
            return self._finish(summary, turns, gave_up, MutationReport.none())
        if not passes(summary):
            return self._finish(summary, turns, Unexplained(), MutationReport.none())
        return self._mutation_round(summary, turns)

    def _writer_turn(self, written: ClaudeRun, summary: SuiteSummary, turns: WriterTurns) -> ClaudeRun | Because:
        """A fix round for a red suite; for a STUCK writer, Opus's verdict and then the writer's turn on it."""
        if not written.gave_up:
            return self._ask(fix_prompt(self.day, summary), turns.round_number, Role.TEST_IMPLEMENT)
        log(f"day{self.day:02d} tests round {turns.round_number}: writer STUCK, the test planner checks the plan")
        replan_instruction = replan_prompt(self.day, excerpt(written, self._pipeline))
        planner_reply = self._ask(replan_instruction, turns.round_number, Role.TEST_PLAN)
        verdict, _, _ = planner_reply.reply.partition("\n")
        log(f"day{self.day:02d} tests round {turns.round_number}: planner verdict: {verdict}")
        if planner_reply.gave_up and is_solution_bug(planner_reply.reply):
            return self._repair(planner_reply, turns)
        if planner_reply.gave_up:
            return Because(text=f"the test planner upheld the writer's STUCK: {excerpt(planner_reply, self._pipeline)}")
        replanned_instruction = replanned_prompt(self.day, excerpt(planner_reply, self._pipeline))
        return self._ask(replanned_instruction, turns.round_number, Role.TEST_IMPLEMENT)

    def _repair(self, planner_reply: ClaudeRun, turns: WriterTurns) -> ClaudeRun | Because:
        """The implementer fixes the confirmed bug; unless the check still passes, the solution is put back."""
        bug = excerpt(planner_reply, self._pipeline)
        snapshot = SolutionSnapshot.of_day(self.day)
        repair = self._ask(repair_prompt(self.day, bug), turns.round_number, Role.IMPLEMENT)
        if repair.gave_up or not self._agents.run_check(self.day):
            snapshot.restore()
            log(f"day{self.day:02d} tests round {turns.round_number}: repair failed, solution restored")
            return Because(
                text=f"solution bug not repaired, solution restored: {bug} | {excerpt(repair, self._pipeline)}"
            )
        log(f"day{self.day:02d} tests round {turns.round_number}: solution repaired, advent-of-code-check passes")
        return self._ask(
            repaired_prompt(self.day, excerpt(repair, self._pipeline)), turns.round_number, Role.TEST_IMPLEMENT
        )

    def _mutation_round(self, summary: SuiteSummary, turns: WriterTurns) -> SuiteOutcome:
        """Mutation-test the green suite; when too few mutants are caught, one more writer turn to strengthen it."""
        mutation = self._agents.run_mutation(self.day)
        if mutation.strong:
            return self._finish(summary, turns, Unexplained(), mutation)
        strengthened = WriterTurns(fix_round=turns.fix_round + 1, replans=turns.replans)
        self._ask(mutants_prompt(self.day, mutation), strengthened.round_number, Role.TEST_IMPLEMENT)
        summary = self._agents.run_suite(self.day)
        if passes(summary):
            mutation = self._agents.run_mutation(self.day)
        return self._finish(summary, strengthened, Unexplained(), mutation)

    def _ask(self, instruction: str, round_number: int, role: Role) -> ClaudeRun:
        """One headless run, logged and recorded; the test writer keeps one session, the others start fresh."""
        writer = role is Role.TEST_IMPLEMENT
        model = self._pipeline.plan_model if role is Role.TEST_PLAN else self._pipeline.impl_model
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
        return SuiteOutcome(
            status=status,
            reason=reason,
            summary=summary,
            fix_rounds=turns.fix_round,
            spend=spend,
            mutation=mutation,
            replans=turns.replans,
        )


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
