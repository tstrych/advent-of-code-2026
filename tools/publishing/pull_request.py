"""One branch and pull request per published run; CI merges it (merge commit) once the gate is green.

The machine keeps committing on its local base branch, so catch-up still sees every day it ran. Each run's
commits are pushed to a fresh `day/NN-<timestamp>` branch and a PR against the base branch is opened. Because
CI merges with a merge commit, the local base stays an ancestor of the remote one, and `sync_base` fast-forwards
it at the start of the next run.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from whenever import Instant

from config.settings import project_root, settings
from tools.clock import file_stamp


class PublishError(RuntimeError):
    """A git or gh step failed; the message names the step and its error output."""


def _run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(command), cwd=project_root(), capture_output=True, text=True, check=False)


def _checked(step: str, *command: str) -> str:
    completed = _run(*command)
    if completed.returncode:
        error_output = (completed.stderr or completed.stdout).strip()
        raise PublishError(f"{step} failed: {error_output[: settings().publishing.push_error_chars]}")
    return completed.stdout.strip()


def sync_base() -> str:
    """Fast-forward the local base branch to the remote one (merged day PRs); a one-line status."""
    publishing = settings().publishing
    try:
        _checked("fetch", publishing.git, "fetch", "-q", publishing.remote, publishing.base_branch)
        _checked("fast-forward", publishing.git, "merge", "-q", "--ff-only", "FETCH_HEAD")
    except PublishError as error:
        return f"not synced with {publishing.remote}/{publishing.base_branch}: {error}"
    return f"synced with {publishing.remote}/{publishing.base_branch}"


def branch_name(day: int, moment: Instant) -> str:
    """A fresh branch per run, e.g. day/03-20261205-053012 (UTC)."""
    return f"{settings().publishing.branch_prefix}{day:02d}-{file_stamp(moment)}"


def open_pull_request(branch: str, title: str, body_file: Path) -> str:
    """Push HEAD to `branch` and open a PR into the base branch; returns the PR URL. Raises PublishError."""
    publishing = settings().publishing
    _checked("push", publishing.git, "push", "-q", publishing.remote, f"HEAD:refs/heads/{branch}")
    return _checked(
        "gh pr create",
        publishing.gh,
        "pr",
        "create",
        "--base",
        publishing.base_branch,
        "--head",
        branch,
        "--title",
        title,
        "--body-file",
        str(body_file),
    )
