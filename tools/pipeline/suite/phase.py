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
from tools.kinds import SuiteSummary, missing_kinds
from tools.pipeline.headless import ClaudeResult, claude
from tools.pipeline.journal import log
from tools.pipeline.ledger import PartLedger, RunStart
from tools.pipeline.report import PartResult
from tools.pipeline.suite.aoc_test import run_aoc_test
from tools.pipeline.suite.roles import Role
from tools.pipeline.suite.verdict import SuiteResult, SuiteStatus, empty_summary, passes, skipped

type Ask = Callable[[str, str, str, PipelineSettings], ClaudeResult]
type RunSuite = Callable[[int], SuiteSummary]


@dataclass(frozen=True)
class SuiteAgents:
    """What the phase calls out to: the headless Claude runner and the aoc-test runner (fakes in tests)."""

    ask: Ask = claude
    run_suite: RunSuite = run_aoc_test


class SuitePhase:
    """Test plan → tests → aoc-test → fix rounds for one solved day."""

    def __init__(self, day: int, pipeline: PipelineSettings, agents: SuiteAgents) -> None:
        """Set up a fresh ledger for the day's test phase, run by `agents`."""
        self.day = day
        self._pipeline = pipeline
        self._agents = agents
        self._session = ""
        self._ledger = PartLedger()

    def run(self) -> SuiteResult:
        """Plan and write the tests, then fix them while red and fix rounds remain."""
        planned = self._ask(self._pipeline.test_plan_command.format(day=self.day), 1, Role.TEST_PLAN)
        if planned.gave_up:
            reason = f"Opus (test planner) couldn't plan the tests: {self._excerpt(planned)}"
            return self._finish(empty_summary(reason), 0, reason)
        written = self._ask(self._pipeline.test_command.format(day=self.day), 1, Role.TEST_IMPLEMENT)
        summary = self._agents.run_suite(self.day)
        fix_round = 0
        while not passes(summary) and not written.gave_up and fix_round < settings().testing.fix_rounds:
            fix_round += 1
            written = self._ask(self._fix_prompt(summary), fix_round + 1, Role.TEST_IMPLEMENT)
            summary = self._agents.run_suite(self.day)
        reason = f"the test writer gave up: {self._excerpt(written)}" if written.gave_up else ""
        return self._finish(summary, fix_round, reason)

    def _excerpt(self, reply: ClaudeResult) -> str:
        return reply.reply[: self._pipeline.excerpt_chars]

    def _fix_prompt(self, summary: SuiteSummary) -> str:
        return prompt("test_fix").format(
            day=self.day,
            missing=", ".join(missing_kinds(summary)) or "none",
            coverage=summary["coverage"],
            floor=settings().testing.day_coverage_floor,
            failures="\n".join(f"- {failure}" for failure in summary["failures"]) or "- none",
        )

    def _ask(self, instruction: str, round_no: int, role: Role) -> ClaudeResult:
        """One headless run, logged and recorded; the test writer keeps one session across its fix rounds."""
        writer = role is Role.TEST_IMPLEMENT
        model = self._pipeline.impl_model if writer else self._pipeline.plan_model
        log(f"day{self.day:02d} tests round {round_no}: {role} ({model})")
        start = RunStart.now(0, round_no, role, model)
        reply = self._agents.ask(instruction, self._session if writer else "", model, self._pipeline)
        if writer:
            self._session = reply.session_id or self._session
        self._ledger.add_run(reply, start)
        return reply

    def _finish(self, summary: SuiteSummary, fix_rounds: int, reason: str) -> SuiteResult:
        status = SuiteStatus.GREEN if passes(summary) else SuiteStatus.RED
        spent = self._ledger.outcome(fix_rounds + 1, reason=reason)
        log(f"day{self.day:02d} tests {status} {reason}".rstrip())
        return {
            "status": status,
            "reason": reason,
            "summary": summary,
            "fix_rounds": fix_rounds,
            "cost": spent["cost"],
            "role_tokens": spent["role_tokens"],
            "tokens": spent["tokens"],
            "seconds": spent["seconds"],
            "turns": spent["turns"],
            "runs": spent["runs"],
        }


def suite_for(
    day: int, pipeline: PipelineSettings, outcomes: dict[int, PartResult], *, dry: bool, agents: SuiteAgents
) -> SuiteResult:
    """Run the test phase after a submit or re-run whose parts are all solved; skip it on dry runs and stuck parts."""
    if dry:
        return skipped("dry run")
    stuck = [part for part, outcome in outcomes.items() if not outcome["ok"]]
    if stuck:
        return skipped(f"part {stuck[0]} is stuck")
    return SuitePhase(day, pipeline, agents).run()
