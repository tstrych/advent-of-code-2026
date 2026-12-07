"""Every tracked Python file is inside the paths the whole-repo gate checks (settings().lint.repo_paths)."""

from __future__ import annotations

import pytest

from config.settings import repo_relative, settings
from tools.lint.sources import python_files
from tools.process import run_in_root

pytestmark = pytest.mark.acceptance


def tracked_python_files() -> set[str]:
    """`git ls-files '*.py'`: every Python file under version control, repo-relative."""
    listed = run_in_root(["git", "ls-files", "*.py"]).checked()
    return set(listed.splitlines())


def gated_python_files() -> set[str]:
    """Every Python file `advent-of-code-lint` (no paths) hands to its path stages."""
    return {repo_relative(path) for path in python_files(list(settings().lint.repo_paths))}


def test_tracked_files_are_gated() -> None:
    """A Python file outside the gate's paths would never be linted, typed or checked for comments."""
    ungated = tracked_python_files() - gated_python_files()
    assert not ungated, f"tracked but outside settings().lint.repo_paths: {sorted(ungated)}"


def test_git_lists_files() -> None:
    """The check above is not vacuous: git sees the repo's Python files."""
    assert "tools/lint/quality.py" in tracked_python_files()
