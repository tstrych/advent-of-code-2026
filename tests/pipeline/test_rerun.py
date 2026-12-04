"""Regression: a re-run must solve every part again, even when answers.json already holds the accepted answers."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.common import Answers
from tools.pipeline import auto
from tools.pipeline.ledger import NotMeasured, Solved, SolvedEarlier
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
    submit_flags: list[bool] = field(default_factory=list)

    def __call__(self, _day: int, part: int, _pipeline: PipelineSettings, *, submit: bool) -> SolverSpy:
        """Mimic PartSolver(day, part, pipeline, submit=...)."""
        self.solved_parts.append(part)
        self.submit_flags.append(submit)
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
    monkeypatch.setattr(auto, "log", ignore_log)
    return solver_spy


def pipeline_with(*, rerun: bool) -> PipelineSettings:
    """The configured pipeline settings with `rerun` set, as `aoc-auto [--rerun]` passes them down."""
    return settings().pipeline.model_copy(update={"rerun": rerun})


def test_rerun_solves_parts_already_accepted(spy: SolverSpy) -> None:
    """With rerun on, both parts are solved again instead of being skipped."""
    auto.solve_day(DAY, pipeline_with(rerun=True), submit=True)
    assert spy.solved_parts == [1, 2]
    assert spy.submit_flags == [True, True]


def test_normal_run_skips_parts_already_accepted(spy: SolverSpy) -> None:
    """Without rerun, accepted parts are reported as solved earlier and not solved again."""
    outcomes = auto.solve_day(DAY, pipeline_with(rerun=False), submit=True)
    assert not spy.solved_parts
    assert list(outcomes.values()) == [SolvedEarlier("11"), SolvedEarlier("22")]
