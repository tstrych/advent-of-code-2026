"""Regression: a re-run must solve every part again, even when answers.json already holds the accepted answers."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.day_files import Answers
from tools.pipeline import auto, journal
from tools.pipeline.ledger import NotMeasured, RunMode, Solved, SolvedEarlier
from tools.pipeline.suite.roles import Spend

pytestmark = pytest.mark.regression

DAY = 2


def accepted_answers(_day: int) -> Answers:
    """Both parts already accepted by AoC."""
    return {"input.txt": {"p1": "11", "p2": "22"}}


def ignore_log(_message: str) -> None:
    """Keep the test output quiet."""


@dataclass
class SolverSpy:
    """Stands in for PartSolver: records which parts it was asked to solve and reports them solved."""

    solved_parts: list[int] = field(default_factory=list)
    modes: list[RunMode] = field(default_factory=list)

    def __call__(self, _day: int, part: int, _pipeline: PipelineSettings, mode: RunMode) -> SolverSpy:
        """Mimic PartSolver(day, part, pipeline, mode)."""
        self.solved_parts.append(part)
        self.modes.append(mode)
        return self

    def solve(self) -> Solved:
        """Report the part as solved in round 1."""
        return Solved("fresh", 1, NotMeasured(), Spend())


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> SolverSpy:
    """Accepted answers on record, a recording solver, and a silent log."""
    solver_spy = SolverSpy()
    monkeypatch.setattr(auto, "load_answers", accepted_answers)
    monkeypatch.setattr(auto, "PartSolver", solver_spy)
    monkeypatch.setattr(journal, "log", ignore_log)
    return solver_spy


def test_rerun_solves_parts_already_accepted(spy: SolverSpy) -> None:
    """With rerun on, both parts are solved again instead of being skipped."""
    mode = auto.run_mode(no_submit=False, rerun=True)
    auto.solve_day(DAY, settings().pipeline, mode)
    assert spy.solved_parts == [1, 2]
    assert spy.modes == [RunMode.RERUN, RunMode.RERUN]


def test_normal_run_skips_parts_already_accepted(spy: SolverSpy) -> None:
    """Without rerun, accepted parts are reported as solved earlier and not solved again."""
    outcomes = auto.solve_day(DAY, settings().pipeline, auto.run_mode(no_submit=False, rerun=False))
    assert not spy.solved_parts
    assert list(outcomes.values()) == [SolvedEarlier("11"), SolvedEarlier("22")]
