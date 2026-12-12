"""A part that goes right: one round, and what each run mode does with the verified answer."""

from __future__ import annotations

import pytest

from tests.pipeline.solving.script import (
    ANSWER,
    DAY,
    REAL_SECONDS,
    RUN_COST_USD,
    SolverScript,
    quick_pipeline,
    website_outcome,
)
from tools.answers import Part
from tools.pipeline.accounting.spend import Role
from tools.pipeline.headless import NewSession
from tools.pipeline.ledger import RunMode, Seconds, Solved
from tools.pipeline.solving.solver import PartSolver
from tools.website.attempts import Verdict

pytestmark = pytest.mark.functional


def solve(part: Part, mode: RunMode) -> Solved:
    """Solve `part` of DAY and insist it was solved."""
    outcome = PartSolver(DAY, part, quick_pipeline(), mode).solve()
    assert isinstance(outcome, Solved), outcome
    return outcome


def test_submit_run_solves_in_round_one(script: SolverScript) -> None:
    """Plan, implement, check, submit once: solved in round 1 with the real input's runtime."""
    outcome = solve(Part.ONE, RunMode.SUBMIT)
    assert (outcome.answer, outcome.round_number, outcome.runtime) == (ANSWER, 1, Seconds(elapsed=REAL_SECONDS))
    assert script.submissions == [(ANSWER, False)]
    assert outcome.spend.submissions == 1


def test_prompts_are_the_slash_commands(script: SolverScript) -> None:
    """The planner gets `/day N` in a new session, the implementer `/impl N 1` in a new session."""
    solve(Part.ONE, RunMode.SUBMIT)
    assert script.plan_calls == [(f"/day {DAY}", NewSession())]
    assert script.implement_calls == [(f"/impl {DAY} 1", NewSession())]


def test_spend_counts_both_roles(script: SolverScript) -> None:
    """The planner's and the implementer's dollars land under their own roles, one agent-log record each."""
    outcome = solve(Part.ONE, RunMode.SUBMIT)
    assert outcome.spend.cost[Role.PLAN] == RUN_COST_USD
    assert outcome.spend.cost[Role.IMPLEMENT] == RUN_COST_USD
    assert [run.role_name for run in outcome.spend.runs] == [Role.PLAN, Role.IMPLEMENT]
    assert outcome.spend.turns == len(script.plan_calls) + len(script.implement_calls)


def test_part_two_fetches_the_unlocked_puzzle(script: SolverScript) -> None:
    """Part 2 first re-fetches the puzzle text and plans with `/part2 N`."""
    solve(Part.TWO, RunMode.SUBMIT)
    assert script.fetched == [DAY]
    assert script.plan_calls[0][0] == f"/part2 {DAY}"


def test_part_one_does_not_fetch(script: SolverScript) -> None:
    """Part 1's puzzle is already there from scaffolding."""
    solve(Part.ONE, RunMode.SUBMIT)
    assert not script.fetched


def test_dry_run_never_submits(script: SolverScript) -> None:
    """A dry run reports the verified answer without sending it anywhere."""
    outcome = solve(Part.ONE, RunMode.DRY)
    assert outcome.answer == ANSWER
    assert not script.submissions
    assert "dry run, not submitted" in outcome.spend.history[-1]


def test_rerun_checks_offline(script: SolverScript) -> None:
    """A re-run compares with the accepted answer instead of contacting Advent of Code."""
    outcome = solve(Part.ONE, RunMode.RERUN)
    assert script.submissions == [(ANSWER, True)]
    assert "checked against the accepted answer" in outcome.spend.history[-1]


def test_already_solved_counts_as_solved(script: SolverScript) -> None:
    """Advent of Code's "already solved" ends the part like a right answer."""
    script.verdicts = [website_outcome(Verdict.ALREADY_SOLVED)]
    assert solve(Part.ONE, RunMode.SUBMIT).round_number == 1
