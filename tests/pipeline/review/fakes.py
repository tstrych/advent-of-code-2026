"""Stand-ins for the reviewer, the fixer, the gate and the day's diff, shared by the review-loop tests."""

from __future__ import annotations

from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord
from tests.pipeline.fakes import RUN_COST_USD, RUN_TOKENS, green_summary
from tools.pipeline.accounting.usage import ModelUsage
from tools.pipeline.headless import ClaudeRun, Resume, Session
from tools.pipeline.ledger import RunMode
from tools.pipeline.review import phase
from tools.pipeline.review.gate import GateRun
from tools.pipeline.review.outcome import ReviewOutcome
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.pipeline.suite.reason import Unexplained

CLEAN_REVIEW = '{"findings": []}'
NAMING_FINDING = (
    '{"findings": [{"path": "days/day03/solution/solve.py", "line": 7, "problem": "generic name data", '
    '"fix": "call it beams"}]}'
)
UNREADABLE_REVIEW = "Looks fine to me!"
DAY = 3


class ScriptedReview(MutableRecord):
    """Plays the reviewer (read-only settings) from `reviews` and the fixer from `fixes`, one reply per call."""

    reviews: list[str]
    fixes: list[str] = Field(default_factory=lambda: ['{"rejected": []}'])
    review_calls: list[str] = Field(default_factory=list)
    fix_calls: list[str] = Field(default_factory=list)

    def __call__(self, instruction: str, _session: Session, model: str, pipeline: PipelineSettings) -> ClaudeRun:
        """Mimic tools.pipeline.headless.claude: the reviewer is recognised by its narrowed allowed tools."""
        reviewing = pipeline.allowed_tools == pipeline.review_tools
        calls, replies = (self.review_calls, self.reviews) if reviewing else (self.fix_calls, self.fixes)
        calls.append(instruction)
        reply = replies[min(len(calls), len(replies)) - 1]
        tokens = {model: ModelUsage(input_tokens=RUN_TOKENS, cost_usd=RUN_COST_USD)}
        session = Resume(session_id=f"s-{len(calls)}")
        return ClaudeRun(reply=reply, cost_usd=RUN_COST_USD, session=session, turns=1, tokens=tokens)


class FakeGate(MutableRecord):
    """Returns the queued gate runs one `prek run --all-files` at a time and counts the runs."""

    queued: list[GateRun]
    runs: int = 0

    def __call__(self, _day: int) -> GateRun:
        """Mimic tools.pipeline.review.gate.run_gate."""
        self.runs += 1
        return self.queued[min(self.runs, len(self.queued)) - 1]


def green_gate() -> GateRun:
    """Every hook passed."""
    return GateRun(green=True, output="all hooks passed")


def red_gate() -> GateRun:
    """advent-of-code-lint failed."""
    return GateRun(
        green=False, output="quality gate (advent-of-code-lint, whole repo)....Failed\nsolve.py:3 too complex"
    )


def fixed_day_changes(_day: int) -> str:
    """A fixed diff instead of git."""
    return "diff --git a/days/day03/solution/solve.py"


def always_green() -> FakeGate:
    """A gate that passes every run."""
    return FakeGate(queued=[green_gate()])


def red_then_green() -> FakeGate:
    """A gate that fails once, then passes."""
    return FakeGate(queued=[red_gate(), green_gate()])


class FakeSnapshots(MutableRecord):
    """Returns the queued day snapshots one call at a time: before and after each fix."""

    queued: list[dict[str, str]]
    taken: int = 0

    def __call__(self, _day: int) -> dict[str, str]:
        """Mimic tools.pipeline.review.snapshot.day_snapshot."""
        self.taken += 1
        return self.queued[min(self.taken, len(self.queued)) - 1]


def renaming_fixer() -> FakeSnapshots:
    """A fixer whose one edit renames `data` to `beams` in solve.py."""
    return FakeSnapshots(queued=[{"solution/solve.py": "data = 1\n"}, {"solution/solve.py": "beams = 1\n"}])


def green_suite() -> SuiteOutcome:
    """A suite that lets the loop run."""
    return SuiteOutcome(status=SuiteStatus.GREEN, reason=Unexplained(), summary=green_summary())


def run_after(claude: ScriptedReview, gate: FakeGate, suite: SuiteOutcome, mode: RunMode) -> ReviewOutcome:
    """The loop after `suite`, whose fixer renames `data` to `beams`."""
    agents = phase.ReviewAgents(ask=claude, run_gate=gate, read_changes=fixed_day_changes, snapshot=renaming_fixer())
    return phase.review_for(DAY, settings().pipeline, suite, mode, agents)


def run_loop(claude: ScriptedReview, gate: FakeGate, mode: RunMode = RunMode.SUBMIT) -> ReviewOutcome:
    """The loop for a day with a green suite."""
    return run_after(claude, gate, green_suite(), mode)
