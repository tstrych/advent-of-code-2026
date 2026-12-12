"""Rounds that fail and go back to the planner: stuck, crashed or timed-out implementers and failing checks."""

from __future__ import annotations

import pytest

from tests.pipeline.solving.script import (
    ANSWER,
    SolverScript,
    Verification,
    crashed_run,
    failing,
    passing,
    reply,
    solve_part_one,
)
from tools.pipeline.headless import Resume
from tools.pipeline.ledger import Solved, Stuck
from tools.runner.wire import Answered, Crashed, RunOutcome, TimedOut, Todo

pytestmark = pytest.mark.functional

TWO_ROUNDS = 2
ANY_REAL_RUN = (
    Crashed(error="ZeroDivisionError"),
    TimedOut(),
    Todo(),
    Answered(answer=ANSWER, seconds=1.0),
)


def test_stuck_implementer_then_solved(script: SolverScript) -> None:
    """An implementer replying STUCK sends its reason to the planner, and round 2 solves the part."""
    script.implementations = [reply("STUCK: the plan's DP is exponential", "i1"), reply("done", "i2")]
    outcome = solve_part_one()
    assert outcome == Solved(answer=ANSWER, round_number=TWO_ROUNDS, runtime=outcome.runtime, spend=outcome.spend)
    revision = script.plan_calls[1][0]
    assert "The implementer gave up: STUCK: the plan's DP is exponential" in revision
    assert "output/PLAN.md" in revision


def test_check_compares_brute_force_before_submit(script: SolverScript) -> None:
    """The check before a submit runs with --diff, so a brute force in solve.py is compared on random inputs."""
    solve_part_one()
    assert all("--diff" in command for command in script.check_commands)
    assert script.check_commands


def test_revision_resumes_the_planner_session(script: SolverScript) -> None:
    """Round 2's planner continues round 1's conversation; implementers always start fresh."""
    script.verifications = [failing(Todo()), passing()]
    solve_part_one()
    assert script.plan_calls[1][1] == Resume(session_id="plan-session")
    assert script.implement_calls[1][1] == script.implement_calls[0][1]


def test_crashed_implementer_counts_as_giving_up(script: SolverScript) -> None:
    """A run the CLI reports as an error (here a timeout) is a failed round, even when the check passes."""
    script.implementations = [crashed_run("claude timed out"), reply("done")]
    outcome = solve_part_one()
    assert isinstance(outcome, Solved)
    assert outcome.round_number == TWO_ROUNDS
    assert "The implementer gave up: claude timed out" in script.plan_calls[1][0]
    assert script.submissions == [(ANSWER, False)]


@pytest.mark.parametrize("real_run", ANY_REAL_RUN)
def test_failing_check_goes_back_to_the_planner(script: SolverScript, real_run: RunOutcome) -> None:
    """Whatever the real input did, a failing advent-of-code-check is quoted to the planner and nothing is submitted."""
    script.verifications = [failing(real_run), passing()]
    outcome = solve_part_one()
    assert isinstance(outcome, Solved)
    check_output = script.verifications[0].check_output
    assert f"After implementation the check fails: {check_output}" in script.plan_calls[1][0]
    assert len(script.submissions) == 1


@pytest.mark.parametrize(
    "real_run",
    [Crashed(error="MemoryError"), TimedOut(), Answered(answer="", seconds=0.1)],
)
def test_passing_check_without_answer_fails(script: SolverScript, real_run: RunOutcome) -> None:
    """Examples pass but the real input crashes, times out or answers nothing: no submission, the planner revises."""
    script.verifications = [Verification(passed=True, real_run=real_run), passing()]
    outcome = solve_part_one()
    assert isinstance(outcome, Solved)
    assert outcome.round_number == TWO_ROUNDS
    assert script.submissions == [(ANSWER, False)]


def test_every_round_failing_ends_stuck(script: SolverScript) -> None:
    """When no round passes, the part is Stuck in the last round, naming the last problem."""
    script.verifications = [failing(Crashed(error="boom"))]
    outcome = solve_part_one(max_rounds=TWO_ROUNDS)
    assert isinstance(outcome, Stuck)
    assert outcome.round_number == TWO_ROUNDS
    assert outcome.reason.startswith(f"all {TWO_ROUNDS} plan→implement rounds failed; last problem: round 2:")
    assert len(script.plan_calls) == len(script.implement_calls) == TWO_ROUNDS
    assert not script.submissions


def test_budget_exhausted_every_round_ends_stuck(script: SolverScript) -> None:
    """An implementer that runs out of budget every round never reaches Advent of Code; the part ends Stuck."""
    script.implementations = [crashed_run("Exceeded the max budget of $3")]
    outcome = solve_part_one(max_rounds=TWO_ROUNDS)
    assert isinstance(outcome, Stuck)
    assert "Exceeded the max budget" in outcome.reason
    assert not script.submissions
