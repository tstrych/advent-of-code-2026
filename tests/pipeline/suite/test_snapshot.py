"""The solution snapshot a failed repair is undone from, and which planner replies start a repair."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import settings
from tools.pipeline.suite.repair import SolutionSnapshot, is_solution_bug

pytestmark = pytest.mark.unit

ORIGINAL = '"""Solve."""\n'
SOLVE = "solve.py"


def test_solution_bug_prefix_starts_a_repair() -> None:
    """The planner's other STUCK replies end the phase; only the solution-bug prefix starts a repair."""
    prefix = settings().testing.solution_bug_prefix
    assert is_solution_bug(f"{prefix}: part1 counts an empty row")
    assert not is_solution_bug("STUCK: the puzzle text is ambiguous")


def test_snapshot_ignores_bytecode(project_scratch: Path) -> None:
    """Bytecode caches are neither saved nor removed on restore."""
    cache = project_scratch / settings().lint.skipped_dirs[-1]
    cache.mkdir()
    (cache / "solve.pyc").write_bytes(b"cached")
    (project_scratch / SOLVE).write_text(ORIGINAL)
    snapshot = SolutionSnapshot.of(project_scratch)
    snapshot.restore()
    assert list(snapshot.saved) == [project_scratch / SOLVE]
    assert (cache / "solve.pyc").exists()
