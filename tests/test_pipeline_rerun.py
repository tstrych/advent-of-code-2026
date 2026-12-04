"""Regression: a re-run must solve every part again, even when answers.json already holds the accepted answers."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from tools.common import Answers
from tools.ops.notify import AutoConfig
from tools.pipeline import auto
from tools.pipeline.report import PartResult, solved_earlier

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

    def __call__(self, _day: int, part: int, _cfg: AutoConfig, *, submit: bool) -> SolverSpy:
        """Mimic PartSolver(day, part, cfg, submit=...)."""
        self.solved_parts.append(part)
        return self

    def solve(self) -> PartResult:
        """Report the part as solved."""
        return solved_earlier("fresh")


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> SolverSpy:
    """Accepted answers on record, a recording solver, and a silent log."""
    solver_spy = SolverSpy()
    monkeypatch.setattr(auto, "load_answers", accepted_answers)
    monkeypatch.setattr(auto, "PartSolver", solver_spy)
    monkeypatch.setattr(auto, "log", ignore_log)
    return solver_spy


def test_rerun_solves_parts_already_accepted(spy: SolverSpy) -> None:
    """With rerun on, both parts are solved again instead of being skipped."""
    auto.solve_day(DAY, {"rerun": True}, submit=True)
    assert spy.solved_parts == [1, 2]


def test_normal_run_skips_parts_already_accepted(spy: SolverSpy) -> None:
    """Without rerun, accepted parts are reported as solved earlier and not solved again."""
    outcomes = auto.solve_day(DAY, {}, submit=True)
    assert not spy.solved_parts
    assert [outcome["answer"] for outcome in outcomes.values()] == ["11", "22"]
