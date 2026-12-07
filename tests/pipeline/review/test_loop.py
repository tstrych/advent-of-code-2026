"""The review loop: verify (gate) → review → fix rounds, with a fake Claude, a fake gate and a fixed diff."""

from __future__ import annotations

import pytest

from config.settings import prompt, settings
from tests.pipeline.fakes import green_summary
from tests.pipeline.review.fakes import (
    CLEAN_REVIEW,
    NAMING_FINDING,
    UNREADABLE_REVIEW,
    FakeGate,
    ScriptedReview,
    always_green,
    fixed_day_changes,
    red_then_green,
)
from tools.pipeline.accounting.spend import Role
from tools.pipeline.ledger import RunMode
from tools.pipeline.review import phase
from tools.pipeline.review.outcome import ReviewOutcome, ReviewStatus
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus, empty_summary
from tools.pipeline.suite.reason import Unexplained

pytestmark = pytest.mark.functional

DAY = 3


def green_suite() -> SuiteOutcome:
    """A suite that lets the loop run."""
    return SuiteOutcome(SuiteStatus.GREEN, Unexplained(), green_summary())


def run_loop(claude: ScriptedReview, gate: FakeGate, mode: RunMode = RunMode.SUBMIT) -> ReviewOutcome:
    """The loop for a day with a green suite."""
    agents = phase.ReviewAgents(ask=claude, run_gate=gate, read_changes=fixed_day_changes)
    return phase.review_for(DAY, settings().pipeline, green_suite(), mode, agents)


def test_clean_first_try_needs_no_fixer() -> None:
    """Green gate and no findings: one gate run, one review, no fix."""
    claude, gate = ScriptedReview([CLEAN_REVIEW]), always_green()
    review = run_loop(claude, gate)
    assert review.status is ReviewStatus.CLEAN
    assert gate.runs == 1
    assert len(claude.review_calls) == 1
    assert not claude.fix_calls
    assert all(word in claude.review_calls[0] for word in ("NAMING", "## Vocabulary"))


def test_red_gate_goes_to_the_fixer_then_passes() -> None:
    """A red gate alone sends its output to the fixer; the next round is clean."""
    claude, gate = ScriptedReview([CLEAN_REVIEW]), red_then_green()
    review = run_loop(claude, gate)
    assert review.status is ReviewStatus.CLEAN
    assert gate.runs == len(review.rounds)
    assert "too complex" in claude.fix_calls[0]


def test_findings_are_fixed_then_clean() -> None:
    """A finding goes to the fixer, numbered; the second review is clean."""
    claude = ScriptedReview([NAMING_FINDING, CLEAN_REVIEW])
    review = run_loop(claude, always_green())
    assert review.status is ReviewStatus.CLEAN
    assert "1. days/day03/solution/solve.py:7 generic name data" in claude.fix_calls[0]
    assert [len(review_round.findings) for review_round in review.rounds] == [1, 0]


def test_findings_left_after_the_rounds_stay_open() -> None:
    """Out of fix rounds the review is OPEN with the last round's findings; rejections reach the next review."""
    rejection = '{"rejected": [{"finding": 1, "reason": "data is the puzzle term"}]}'
    claude = ScriptedReview([NAMING_FINDING], fixes=[rejection])
    review = run_loop(claude, always_green())
    fix_rounds = settings().pipeline.review_rounds
    assert review.status is ReviewStatus.OPEN
    assert len(claude.fix_calls) == fix_rounds
    assert len(review.open_findings) == 1
    assert "data is the puzzle term" in claude.review_calls[1]
    first_rejection = review.rounds[0].rejected[0]
    assert first_rejection.finding == 1


def test_unreadable_review_retried_then_finding() -> None:
    """Prose instead of JSON: one retry, then the finding "review output unreadable"."""
    claude = ScriptedReview([UNREADABLE_REVIEW])
    review = run_loop(claude, always_green())
    first_round = review.rounds[0]
    assert claude.review_calls[1] == prompt("review_retry")
    assert first_round.findings[0].problem.startswith("review output unreadable")
    assert review.status is ReviewStatus.OPEN


def test_unreadable_review_recovers_on_retry() -> None:
    """The retry answers JSON: the round counts as clean."""
    claude = ScriptedReview([UNREADABLE_REVIEW, f"```json\n{CLEAN_REVIEW}\n```"])
    review = run_loop(claude, always_green())
    assert review.status is ReviewStatus.CLEAN


def test_runs_are_split_into_review_and_fix_roles() -> None:
    """Every run is recorded under REVIEW or FIX, with dollars under both roles."""
    claude = ScriptedReview([NAMING_FINDING, CLEAN_REVIEW])
    review = run_loop(claude, always_green())
    assert {run.role_name for run in review.spend.runs} == {Role.REVIEW, Role.FIX}
    assert {run.stage for run in review.spend.runs} == {"Review"}
    assert review.spend.cost[Role.REVIEW] > 0
    assert review.spend.cost[Role.FIX] > 0


def test_dry_run_skips_the_loop() -> None:
    """--no-submit never runs the gate or a reviewer."""
    claude, gate = ScriptedReview([CLEAN_REVIEW]), always_green()
    review = run_loop(claude, gate, RunMode.DRY)
    assert review.status is ReviewStatus.SKIPPED
    assert not gate.runs
    assert not claude.review_calls


def test_red_suite_skips_the_loop() -> None:
    """A day whose tests are red is not reviewed."""
    claude, gate = ScriptedReview([CLEAN_REVIEW]), always_green()
    agents = phase.ReviewAgents(ask=claude, run_gate=gate, read_changes=fixed_day_changes)
    red = SuiteOutcome(SuiteStatus.RED, Unexplained(), empty_summary("failing"))
    review = phase.review_for(DAY, settings().pipeline, red, RunMode.RERUN, agents)
    assert review.status is ReviewStatus.SKIPPED
    assert not gate.runs
