"""TESTHOME001: a day's tests live in its tests/ folder; solution/ holds only the solution.

A test module under a day's solution/ (settings().lint.misplaced_tests) is reported with its home: the same path
under the day's tests/unit/, so `solution/panel/test_wiring.py` belongs in `tests/unit/panel/test_wiring.py`.
"""

from __future__ import annotations

from pathlib import PurePosixPath

from config.settings import repo_relative, settings
from tools.lint.sources import python_files


def unit_test_home(path: str) -> str:
    """Where a test found inside solution/ belongs: the same path under the day's tests/unit/."""
    lint = settings().lint
    return path.replace(lint.solution_folder_part, lint.unit_tests_folder_part, 1)


def _misplaced(path: str) -> bool:
    return any(PurePosixPath(path).full_match(pattern) for pattern in settings().lint.misplaced_tests)


def misplaced_test_issues(paths: list[str]) -> list[str]:
    """The TESTHOME001 line for every repo-relative path that is a test inside a day's solution/."""
    return [
        f"{path}:1 TESTHOME001 a test inside solution/: move it to {unit_test_home(path)}"
        for path in paths
        if _misplaced(path)
    ]


def test_home_issues(paths: list[str]) -> list[str]:
    """Tests inside a day's solution/ under the linted paths."""
    return misplaced_test_issues([repo_relative(path) for path in python_files(paths)])
