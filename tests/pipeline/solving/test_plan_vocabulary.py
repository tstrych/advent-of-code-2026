"""A plan whose `## Vocabulary` is missing or repeats a word gets one planner turn before the implementer reads it."""

from __future__ import annotations

import pytest

from tests.pipeline.solving.script import ANSWER, SolverScript, solve_part_one
from tools.pipeline.headless import Resume
from tools.pipeline.ledger import Solved

pytestmark = pytest.mark.functional

MISSING = "PLAN.md has no `## Vocabulary` entries"
REPEATED = "`## Vocabulary` lists `edge` 2 times"
PLANNER_TURNS = 2


def test_complete_vocabulary_needs_no_extra_turn(script: SolverScript) -> None:
    """A plan with a complete vocabulary goes straight to the implementer."""
    solve_part_one()
    assert len(script.plan_calls) == 1
    assert script.vocabulary_checks == 1


def test_planner_fixes_vocabulary_in_its_session(script: SolverScript) -> None:
    """The planner is told what is wrong and the rule, in the session that wrote the plan."""
    script.vocabulary = [[MISSING], []]
    solve_part_one()
    assert len(script.plan_calls) == PLANNER_TURNS
    instruction, session = script.plan_calls[1]
    assert MISSING in instruction
    assert "one concept, one word" in instruction
    assert session == Resume(session_id="plan-session")


def test_fixed_vocabulary_leaves_no_trace(script: SolverScript) -> None:
    """Once fixed, the part solves as usual and the history does not mention the vocabulary."""
    script.vocabulary = [[MISSING], []]
    outcome = solve_part_one()
    assert outcome == Solved(answer=ANSWER, round_number=1, runtime=outcome.runtime, spend=outcome.spend)
    assert not any("vocabulary" in line for line in outcome.spend.history)


def test_vocabulary_still_broken_is_recorded(script: SolverScript) -> None:
    """One turn only: a vocabulary still broken is noted in the history and the part is still solved."""
    script.vocabulary = [[REPEATED]]
    outcome = solve_part_one()
    assert isinstance(outcome, Solved)
    assert len(script.plan_calls) == PLANNER_TURNS
    assert outcome.spend.history[0] == f"round 1: plan vocabulary still broken: {REPEATED}"
