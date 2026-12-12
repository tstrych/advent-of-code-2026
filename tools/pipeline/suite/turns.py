"""Who takes the test phase's turns (SuiteAgents, faked in tests) and how many the writer has had (WriterTurns)."""

from __future__ import annotations

from collections.abc import Callable

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import Record
from tools.kinds import SuiteSummary
from tools.pipeline.headless import ClaudeRun, Session, claude
from tools.pipeline.suite.advent_of_code_test import run_advent_of_code_test
from tools.pipeline.suite.mutation import MutationReport, mutate_day
from tools.pipeline.suite.outcome import passes
from tools.pipeline.suite.repair import check_passes

type Ask = Callable[[str, Session, str, PipelineSettings], ClaudeRun]
type RunSuite = Callable[[int], SuiteSummary]
type RunMutation = Callable[[int], MutationReport]
type RunCheck = Callable[[int], bool]


class SuiteAgents(Record):
    """What the phase calls out to: headless Claude and the test, mutation-test and check commands (fakes in tests)."""

    ask: Ask = claude
    run_suite: RunSuite = run_advent_of_code_test
    run_mutation: RunMutation = mutate_day
    run_check: RunCheck = check_passes


class WriterTurns(Record):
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
            return WriterTurns(fix_round=self.fix_round, replans=self.replans + 1)
        return WriterTurns(fix_round=self.fix_round + 1, replans=self.replans)
