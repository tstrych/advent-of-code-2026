"""Repairing a solution bug the test planner confirmed after the answers were accepted.

The accepted answers are ground truth: after the implementer's fix `advent-of-code-check N` must still pass, or the
solution folder is put back exactly as the snapshot taken before the fix holds it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.settings import settings
from tools.commands import check_command
from tools.day_files import solution_dir
from tools.process import run_in_root


def check_passes(day: int) -> bool:
    """`advent-of-code-check N` passes: the examples and the real input still give the recorded answers."""
    return run_in_root(check_command([day])).succeeded


def is_solution_bug(reply: str) -> bool:
    """The planner upheld a STUCK because the solution, not the plan, is wrong."""
    return reply.startswith(settings().testing.solution_bug_prefix)


def _source_files(folder: Path) -> list[Path]:
    skipped = set(settings().lint.skipped_dirs)
    found = (path for path in folder.rglob("*") if path.is_file())
    return [path for path in found if skipped.isdisjoint(path.parts)]


@dataclass(frozen=True)
class SolutionSnapshot:
    """Every source file of a day's solution folder as it was, to put back after a failed repair."""

    folder: Path
    saved: dict[Path, bytes]

    @classmethod
    def of(cls, folder: Path) -> SolutionSnapshot:
        """The folder's files and their bytes, now."""
        return cls(folder, {path: path.read_bytes() for path in _source_files(folder)})

    @classmethod
    def of_day(cls, day: int) -> SolutionSnapshot:
        """The day's solution folder, now."""
        return cls.of(solution_dir(day))

    def restore(self) -> None:
        """Remove the files the repair added and write every saved file back."""
        for added in set(_source_files(self.folder)) - self.saved.keys():
            added.unlink()
        for path, original in self.saved.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(original)
