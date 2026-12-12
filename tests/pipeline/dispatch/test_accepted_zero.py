"""Regression: an accepted answer of 0 counts as accepted, so a submit run does not solve that part again."""

from __future__ import annotations

import pytest

from config.settings import settings
from tools.answers import Answers, Part
from tools.pipeline import auto
from tools.pipeline.dispatch.agents import DayAgents
from tools.pipeline.ledger import RunMode, Solved, SolvedEarlier

pytestmark = pytest.mark.regression

DAY = 2


def zero_accepted(_day: int) -> Answers:
    """Part 1 accepted with the answer 0, part 2 with 7."""
    return {settings().paths.input_file: {"p1": 0, "p2": 7}}


def never_solve(_day: int, part: Part, _pipeline: object, _mode: RunMode) -> Solved:
    """Fails the test: no part should be solved again."""
    raise AssertionError(f"part {part} was solved again")


def test_zero_answer_is_solved_earlier(monkeypatch: pytest.MonkeyPatch) -> None:
    """Both parts come back as SolvedEarlier, 0 included."""
    monkeypatch.setattr(auto, "load_answers", zero_accepted)
    outcomes = auto.solve_day(DAY, settings().pipeline, RunMode.SUBMIT, DayAgents(solve_part=never_solve))
    assert outcomes == {Part.ONE: SolvedEarlier(answer="0"), Part.TWO: SolvedEarlier(answer="7")}
