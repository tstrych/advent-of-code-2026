"""Regression: inside a git hook GIT_DIR points at the real repository; the isolated copy must never touch it.

A commit hook runs the test suite with GIT_DIR exported. The copy's `git init` then re-initialised the real
repository instead of the copy and set `core.bare = true` on it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import settings
from tests.isolation import IsolatedProject, forget_git_location
from tools.process import run_in_root

pytestmark = pytest.mark.regression

HOOK_FOLDER = "hook-repository"


@pytest.fixture
def hook_repository(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A stand-in for the repository a commit hook runs in, exported through GIT_DIR as git does."""
    forget_git_location(monkeypatch)
    repository = project_scratch / HOOK_FOLDER
    repository.mkdir()
    run_in_root([settings().publishing.git, "-C", str(repository), "init", "-q"]).checked()
    monkeypatch.setenv("GIT_DIR", str(repository / ".git"))
    return repository


def bare_setting(repository: Path) -> str:
    """The repository's core.bare value as git prints it."""
    git_folder = repository / ".git"
    git_dir = f"--git-dir={git_folder}"
    completed = run_in_root([settings().publishing.git, git_dir, "config", "core.bare"])
    return completed.stdout.strip()


def test_copy_leaves_hook_repository_alone(hook_repository: Path, isolated_project: IsolatedProject) -> None:
    """The copy becomes its own repository; the hook's repository stays a work tree."""
    assert (isolated_project.root / ".git").is_dir()
    assert bare_setting(hook_repository) == "false"
