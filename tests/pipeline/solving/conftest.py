"""The solver tests run against a SolverScript: no Claude, no advent-of-code-check subprocess, no Advent of Code."""

from __future__ import annotations

import pytest

from tests.pipeline.solving.script import SolverScript
from tools.pipeline.solving import rounds, solver
from tools.website import api


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch) -> SolverScript:
    """A default script (plan, implement, check passes, Advent of Code says right) wired into the solver."""
    scripted = SolverScript()
    monkeypatch.setattr(solver, "claude", scripted.claude)
    monkeypatch.setattr(solver, "plan_vocabulary_problems", scripted.plan_vocabulary_problems)
    monkeypatch.setattr(rounds, "run_in_root", scripted.run_check)
    monkeypatch.setattr(rounds, "run_part", scripted.run_real)
    monkeypatch.setattr(api, "submit", scripted.submit)
    monkeypatch.setattr(api, "fetch_puzzle", scripted.fetch_puzzle)
    return scripted
