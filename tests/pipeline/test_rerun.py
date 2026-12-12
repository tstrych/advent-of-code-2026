"""Regression: a re-run must solve every part again, even when answers.json already holds the accepted answers."""

from __future__ import annotations

import pytest
from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord
from tools.answers import Answers
from tools.pipeline import auto
from tools.pipeline.accounting.spend import Spend
from tools.pipeline.dispatch.agents import DayAgents
from tools.pipeline.ledger import NotMeasured, RunMode, Solved, SolvedEarlier

pytestmark = pytest.mark.regression

DAY = 2


def accepted_answers(_day: int) -> Answers:
    """Both parts already accepted by Advent of Code."""
    return {"input.txt": {"p1": "11", "p2": "22"}}


class SolverSpy(MutableRecord):
    """Stands in for PartSolver: records which parts it was asked to solve and reports them solved."""

    solved_parts: list[int] = Field(default_factory=list)
    modes: list[RunMode] = Field(default_factory=list)

    def __call__(self, _day: int, part: int, _pipeline: PipelineSettings, mode: RunMode) -> Solved:
        """Record the part and report it solved in round 1."""
        self.solved_parts.append(part)
        self.modes.append(mode)
        return Solved(answer="fresh", round_number=1, runtime=NotMeasured(), spend=Spend())


@pytest.fixture
def solver_spy(monkeypatch: pytest.MonkeyPatch) -> SolverSpy:
    """Accepted answers on record, and a recording solver."""
    recording_solver = SolverSpy()
    monkeypatch.setattr(auto, "load_answers", accepted_answers)
    return recording_solver


def test_rerun_solves_parts_already_accepted(solver_spy: SolverSpy) -> None:
    """With rerun on, both parts are solved again instead of being skipped."""
    mode = auto.run_mode(no_submit=False, rerun=True)
    auto.solve_day(DAY, settings().pipeline, mode, DayAgents(solve_part=solver_spy))
    assert solver_spy.solved_parts == [1, 2]
    assert solver_spy.modes == [RunMode.RERUN, RunMode.RERUN]


def test_normal_run_skips_parts_already_accepted(solver_spy: SolverSpy) -> None:
    """Without rerun, accepted parts are reported as solved earlier and not solved again."""
    outcomes = auto.solve_day(
        DAY, settings().pipeline, auto.run_mode(no_submit=False, rerun=False), DayAgents(solve_part=solver_spy)
    )
    assert not solver_spy.solved_parts
    assert list(outcomes.values()) == [SolvedEarlier(answer="11"), SolvedEarlier(answer="22")]
