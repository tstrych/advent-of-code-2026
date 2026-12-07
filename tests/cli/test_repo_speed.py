"""The everyday commands stay fast: `advent-of-code-check 1` and `advent-of-code-lint` on a small path.

The budgets live in settings().testing; a command still running at its budget is killed and the test fails.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from config.settings import settings
from tools.day_files import input_files
from tools.process import Completed, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.performance

CHECKED_DAY = 1


def timed_script(script: str, arguments: list[str], budget_s: float) -> float:
    """Seconds the console script took; fails when it exits non-zero or outlives `budget_s`."""
    executable = Path(python_executable()).parent / script
    started = time.perf_counter()
    completed = run_in_root_within([str(executable), *arguments], budget_s)
    elapsed = time.perf_counter() - started
    command_line = " ".join([script, *arguments])
    assert isinstance(completed, Completed), f"{command_line} still running after {budget_s}s"
    assert completed.succeeded, completed.output
    return elapsed


def test_check_is_fast() -> None:
    """`advent-of-code-check 1` (both parts on the real input, plus regressions); skipped without the private input."""
    if not input_files(CHECKED_DAY).real_input.exists():
        pytest.skip(f"day {CHECKED_DAY} input is private and absent here")
    budget = settings().testing.check_budget_s
    assert timed_script("advent-of-code-check", [str(CHECKED_DAY)], budget) < budget


def test_lint_is_fast() -> None:
    """`advent-of-code-lint --no-fix` on one small package: every path stage, without rewriting files."""
    testing = settings().testing
    elapsed = timed_script("advent-of-code-lint", ["--no-fix", testing.lint_budget_path], testing.lint_budget_s)
    assert elapsed < testing.lint_budget_s
