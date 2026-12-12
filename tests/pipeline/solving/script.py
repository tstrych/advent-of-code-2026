"""A scripted world for PartSolver: replies, plan vocabularies, check results and website verdicts, in order.

Each queue hands out one entry per call and repeats its last entry once exhausted; every call is recorded.
"""

from __future__ import annotations

from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord, Record
from tools.answers import Part
from tools.pipeline.accounting.usage import ModelUsage
from tools.pipeline.headless import ClaudeRun, Resume, Session
from tools.pipeline.ledger import RunMode, Solved, Stuck
from tools.pipeline.solving.solver import PartSolver
from tools.process import Completed
from tools.runner.wire import Answered, RunOutcome
from tools.website.attempts import Outcome, Verdict

DAY = 3
ANSWER = "42"
RUN_COST_USD = 0.25
REAL_SECONDS = 1.5
CHECK_PASSED = "day03 ex.p1=OK in.p1=42?"
CHECK_FAILED = "day03 ex.p1=FAIL (expected 7, got 8)"


def reply(text: str, session_id: str = "plan-session") -> ClaudeRun:
    """A finished headless run replying `text`, resumable as `session_id`."""
    tokens = {"model": ModelUsage(output_tokens=1, cost_usd=RUN_COST_USD)}
    return ClaudeRun(reply=text, cost_usd=RUN_COST_USD, session=Resume(session_id=session_id), turns=1, tokens=tokens)


def crashed_run(text: str) -> ClaudeRun:
    """A run the CLI reported as an error (timeout, budget exhausted, crash), leaving no session."""
    return ClaudeRun(reply=text, is_error=True)


class Verification(Record):
    """What `advent-of-code-check` printed (and whether it passed) plus the real-input run's outcome."""

    passed: bool
    real_run: RunOutcome
    check_output: str = CHECK_PASSED


def passing(answer: str = ANSWER) -> Verification:
    """The check passes and the real input answers `answer`."""
    return Verification(passed=True, real_run=Answered(answer=answer, seconds=REAL_SECONDS))


def failing(real_run: RunOutcome, check_output: str = CHECK_FAILED) -> Verification:
    """The check fails; the real input gives `real_run`."""
    return Verification(passed=False, real_run=real_run, check_output=check_output)


def website_outcome(kind: Verdict, detail: str = "") -> Outcome:
    """An Advent of Code outcome."""
    return Outcome(verdict=kind, detail=detail)


def _next[Entry](queue: list[Entry], calls: int) -> Entry:
    return queue[min(calls, len(queue)) - 1]


class SolverScript(MutableRecord):
    """The replies, checks and verdicts a PartSolver meets, and what it asked for."""

    plans: list[ClaudeRun] = Field(default_factory=lambda: [reply("plan written")])
    implementations: list[ClaudeRun] = Field(default_factory=lambda: [reply("implemented", "impl-session")])
    verifications: list[Verification] = Field(default_factory=lambda: [passing()])
    verdicts: list[Outcome] = Field(default_factory=lambda: [website_outcome(Verdict.RIGHT)])
    plan_calls: list[tuple[str, Session]] = Field(default_factory=list)
    implement_calls: list[tuple[str, Session]] = Field(default_factory=list)
    checks: int = 0
    check_commands: list[tuple[str, ...]] = Field(default_factory=list)
    submissions: list[tuple[str, bool]] = Field(default_factory=list)
    fetched: list[int] = Field(default_factory=list)
    vocabulary: list[list[str]] = Field(default_factory=lambda: [list[str]()])
    vocabulary_checks: int = 0

    def claude(self, instruction: str, session: Session, model: str, pipeline: PipelineSettings) -> ClaudeRun:
        """Mimic headless.claude: the planner is recognised by its model."""
        if model == pipeline.plan_model:
            self.plan_calls.append((instruction, session))
            return _next(self.plans, len(self.plan_calls))
        self.implement_calls.append((instruction, session))
        return _next(self.implementations, len(self.implement_calls))

    def run_check(self, command: list[str]) -> Completed:
        """Mimic run_in_root for `advent-of-code-check DAY`."""
        self.checks += 1
        self.check_commands.append(tuple(command))
        planned = _next(self.verifications, self.checks)
        return Completed(
            command=tuple(command), status=0 if planned.passed else 1, stdout=planned.check_output, stderr=""
        )

    def run_real(self, _day: int, _part: Part, _filename: str, _timeout: float) -> RunOutcome:
        """Mimic run_part on the real input (called right after the check)."""
        return _next(self.verifications, self.checks).real_run

    def submit(self, _day: int, _part: Part, answer: str, *, offline: bool = False) -> Outcome:
        """Mimic api.submit."""
        self.submissions.append((answer, offline))
        return _next(self.verdicts, len(self.submissions))

    def fetch_puzzle(self, day: int) -> None:
        """Mimic api.fetch_puzzle."""
        self.fetched.append(day)

    def plan_vocabulary_problems(self, _day: int) -> list[str]:
        """Mimic vocabulary.plan_vocabulary_problems: by default every plan's vocabulary is complete."""
        self.vocabulary_checks += 1
        return _next(self.vocabulary, self.vocabulary_checks)


def quick_pipeline(**overrides: object) -> PipelineSettings:
    """The configured pipeline settings with no real rate-limit wait, plus `overrides`."""
    return settings().pipeline.model_copy(update={"rate_limit_sleep_s": 0.001, **overrides})


def solve_part_one(**overrides: object) -> Solved | Stuck:
    """Solve part 1 of DAY on a submit run with quick_pipeline(**overrides)."""
    return PartSolver(DAY, Part.ONE, quick_pipeline(**overrides), RunMode.SUBMIT).solve()
