"""Stand-ins for the headless Claude runner and advent-of-code-test, shared by the test-phase tests."""

from __future__ import annotations

from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord
from tools.kinds import KindTally, SuiteSummary
from tools.pipeline.accounting.usage import ModelUsage
from tools.pipeline.headless import ClaudeRun, Resume, Session
from tools.pipeline.suite.mutation import MutationReport

TESTS_PER_KIND = 2
RUN_COST_USD = 0.5
RUN_TOKENS = 1000
MUTANTS = 10


def passing_tally() -> KindTally:
    """A kind whose tests all pass."""
    return {"passed": TESTS_PER_KIND, "failed": 0, "skipped": 0}


def green_summary() -> SuiteSummary:
    """Every required kind passing, coverage at 100%."""
    kinds = {kind: passing_tally() for kind in settings().testing.required_day_kinds}
    return {"green": True, "kinds": kinds, "coverage": 100, "failures": []}


def red_summary() -> SuiteSummary:
    """One failing test and one required kind missing."""
    kinds = {kind: passing_tally() for kind in settings().testing.required_day_kinds[1:]}
    return {"green": False, "kinds": kinds, "coverage": 50, "failures": ["days/day03/tests/test_unit.py::test_parse"]}


class FakeClaude(MutableRecord):
    """Answers every prompt with a fixed-cost run and records (instruction, session, model).

    The replies are the queued ones in order (a `STUCK: ...` makes that run give up), then "done".
    """

    calls: list[tuple[str, Session, str]] = Field(default_factory=list)
    replies: list[str] = Field(default_factory=list)

    def __call__(self, instruction: str, session: Session, model: str, _pipeline: PipelineSettings) -> ClaudeRun:
        """Mimic tools.pipeline.headless.claude."""
        self.calls.append((instruction, session, model))
        tokens = {model: ModelUsage(input_tokens=RUN_TOKENS, cost_usd=RUN_COST_USD)}
        reply = self.replies.pop(0) if self.replies else "done"
        session = Resume(session_id=f"session-{model}")
        return ClaudeRun(reply=reply, cost_usd=RUN_COST_USD, session=session, turns=1, tokens=tokens)


class FakeSuite(MutableRecord):
    """Returns the queued summaries one advent-of-code-test run at a time and counts the runs."""

    queued: list[SuiteSummary]
    runs: int = 0

    def __call__(self, _day: int) -> SuiteSummary:
        """Mimic tools.pipeline.suite.advent_of_code_test.run_advent_of_code_test."""
        self.runs += 1
        return self.queued[min(self.runs, len(self.queued)) - 1]


def strong_mutation() -> MutationReport:
    """Every mutant caught."""
    return MutationReport(caught=MUTANTS, total=MUTANTS, survivors=())


def weak_mutation() -> MutationReport:
    """Half the mutants survived."""
    survivors = tuple(f"solve.x_part1__mutmut_{number}" for number in range(MUTANTS // 2))
    return MutationReport(caught=MUTANTS // 2, total=MUTANTS, survivors=survivors)


class FakeMutation(MutableRecord):
    """Returns the queued mutation reports one run at a time and counts the runs; never runs mutmut."""

    queued: list[MutationReport] = Field(default_factory=lambda: [strong_mutation()])
    runs: int = 0

    def __call__(self, _day: int) -> MutationReport:
        """Mimic tools.pipeline.suite.mutation.mutate_day."""
        self.runs += 1
        return self.queued[min(self.runs, len(self.queued)) - 1]
