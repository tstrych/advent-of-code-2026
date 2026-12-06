"""The review gate runs in a scratch worktree of HEAD holding only the reviewed day, on this checkout's venv."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import repo_relative, settings
from tests.isolation import forget_git_location
from tools.day_files import day_dir
from tools.pipeline.review.gate import day_worktree
from tools.process import git

pytestmark = pytest.mark.component

DAY = 3


def committed_days() -> set[str]:
    """The day folders HEAD holds."""
    days_folder = settings().paths.days
    listed = git("ls-tree", "--name-only", "HEAD", f"{days_folder}/").stdout.split()
    return {Path(path).name for path in listed if Path(path).name.startswith("day")}


def test_worktree_holds_head_and_the_day_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """Days left unpublished in this checkout are absent; the reviewed day is there; the worktree is removed after."""
    forget_git_location(monkeypatch)
    with day_worktree(DAY) as worktree:
        days_root = worktree / settings().paths.days
        present = {folder.name for folder in days_root.glob("day[0-9][0-9]")}
        reviewed = (worktree / repo_relative(day_dir(DAY))).is_dir()
    assert (present, reviewed) == (committed_days(), True)
    assert not worktree.exists()
    assert str(worktree) not in git("worktree", "list").stdout
