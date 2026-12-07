"""What Advent of Code's verdicts do to a part: wrong then right, too many wrong answers, refusals and rate limits."""

from __future__ import annotations

import pytest

from tests.pipeline.solving.script import ANSWER, SolverScript, passing, solve_part_one, website_outcome
from tools.pipeline.ledger import Solved, Stuck
from tools.website.attempts import Verdict

pytestmark = pytest.mark.functional

WRONG_ANSWER = "41"
TWO = 2
THREE = 3


def test_wrong_then_right(script: SolverScript) -> None:
    """A too-low answer goes back to the planner with the verdict; the revised answer is accepted in round 2."""
    script.verifications = [passing(WRONG_ANSWER), passing()]
    script.verdicts = [website_outcome(Verdict.TOO_LOW), website_outcome(Verdict.RIGHT)]
    outcome = solve_part_one()
    assert isinstance(outcome, Solved)
    assert (outcome.answer, outcome.round_number) == (ANSWER, TWO)
    assert script.submissions == [(WRONG_ANSWER, False), (ANSWER, False)]
    assert f"Advent of Code rejected {WRONG_ANSWER} for part 1: too low" in script.plan_calls[1][0]
    assert outcome.spend.submissions == TWO


def test_too_many_wrong_answers_end_stuck(script: SolverScript) -> None:
    """After max_submits wrong answers the part stops, even with rounds left."""
    script.verdicts = [website_outcome(Verdict.WRONG)]
    outcome = solve_part_one(max_submits=TWO, max_rounds=THREE)
    assert isinstance(outcome, Stuck)
    assert outcome.round_number == TWO
    assert outcome.reason.startswith(f"{TWO} wrong answers were submitted")
    assert len(script.submissions) == TWO


def test_refused_answers_do_not_count_as_wrong(script: SolverScript) -> None:
    """attempts.json refusing a guess spends no submission budget: the part runs out of rounds instead."""
    script.verdicts = [website_outcome(Verdict.REJECTED, "already tried")]
    outcome = solve_part_one(max_submits=1, max_rounds=TWO)
    assert isinstance(outcome, Stuck)
    assert outcome.reason.startswith(f"all {TWO} plan→implement rounds failed")
    assert "rejected: already tried" in outcome.reason


def test_rate_limit_is_waited_out(script: SolverScript) -> None:
    """A rate-limited submission is retried after the wait, and the retry's verdict counts."""
    script.verdicts = [website_outcome(Verdict.RATE_LIMITED, "41s left"), website_outcome(Verdict.RIGHT)]
    outcome = solve_part_one()
    assert isinstance(outcome, Solved)
    assert outcome.round_number == 1
    assert script.submissions == [(ANSWER, False), (ANSWER, False)]
    assert outcome.spend.history == [f"round 1: submitted {ANSWER} → right"]


def test_wrong_answers_are_in_the_history(script: SolverScript) -> None:
    """Each submission and its verdict is a history line for the e-mail."""
    script.verdicts = [website_outcome(Verdict.TOO_HIGH), website_outcome(Verdict.RIGHT)]
    outcome = solve_part_one()
    assert outcome.spend.history == [
        f"round 1: submitted {ANSWER} → too high",
        f"round 2: submitted {ANSWER} → right",
    ]
