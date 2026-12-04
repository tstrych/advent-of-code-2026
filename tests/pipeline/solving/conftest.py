"""The solver tests run against a SolverScript: no Claude, no aoc-check subprocess, no AoC."""

from __future__ import annotations

import pytest

from tests.pipeline.solving.script import SolverScript
from tools.aoc import api
from tools.pipeline import solver


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch) -> SolverScript:
    """A default script (plan, implement, check passes, AoC says right) wired into the solver."""
    scripted = SolverScript()
    monkeypatch.setattr(solver, "claude", scripted.claude)
    monkeypatch.setattr(solver, "run_in_root", scripted.run_check)
    monkeypatch.setattr(solver, "run_part", scripted.run_real)
    monkeypatch.setattr(api, "submit", scripted.submit)
    monkeypatch.setattr(api, "fetch_puzzle", scripted.fetch_puzzle)
    return scripted
