"""CrossHair searches the deal contracts of lib/ for counterexamples (bounded symbolic execution).

Each run gets settings().testing.crosshair_condition_timeout_s per condition, so "no counterexample" means none
was found within that budget, not a proof. Skipped when crosshair-tool is not installed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import settings
from tools.process import Completed, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.contract

pytest.importorskip("crosshair")

SEARCHED = ("lib.search.bfs", "lib.sequences.find_cycle")
TYPE_ALIAS_CRASH = "crosshair 0.0.x crashes resolving PEP 695 type aliases (Interval, WeightedEdges) on 3.15"
BLOCKED = ("lib.search.dijkstra", "lib.sequences.merge_intervals")
BROKEN_CONTRACT = '''"""A postcondition that the identity function breaks for every negative number."""

import deal


def is_positive(number: int) -> bool:
    """Above zero."""
    return number > 0


@deal.post(is_positive)
def identity(number: int) -> int:
    """The number itself."""
    return number
'''


def crosshair_check(target: str) -> Completed:
    """`crosshair check --analysis_kind=deal` on a module path, file or qualified function name."""
    testing = settings().testing
    command = [
        python_executable(),
        "-m",
        "crosshair",
        "check",
        "--analysis_kind=deal",
        f"--per_condition_timeout={testing.crosshair_condition_timeout_s}",
        target,
    ]
    completed = run_in_root_within(command, testing.crosshair_run_timeout_s)
    assert isinstance(completed, Completed), f"crosshair still running on {target} after {completed.timeout_s}s"
    return completed


@pytest.mark.parametrize("target", SEARCHED)
def test_no_counterexample(target: str) -> None:
    """Symbolic search finds no input that breaks the contract within the budget."""
    completed = crosshair_check(target)
    assert completed.succeeded, completed.output


@pytest.mark.xfail(reason=TYPE_ALIAS_CRASH, strict=True)
@pytest.mark.parametrize("target", BLOCKED)
def test_blocked_by_crosshair(target: str) -> None:
    """Strict xfail: once crosshair handles these signatures, this fails and they move to SEARCHED."""
    completed = crosshair_check(target)
    assert completed.succeeded, completed.output


def test_counterexample_is_found(project_scratch: Path) -> None:
    """The search is not vacuous: a contract that is plainly false gets a counterexample."""
    module = project_scratch / "broken_contract.py"
    module.write_text(BROKEN_CONTRACT)
    completed = crosshair_check(str(module))
    assert not completed.succeeded
    assert "identity" in completed.output
