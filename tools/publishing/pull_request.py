"""One branch and pull request per published run; CI merges it (merge commit) once the gate is green.

The machine keeps committing on its local base branch, so catch-up still sees every day it ran. Each run's
commits are pushed to a fresh `day/NN-<timestamp>` branch and a PR against the base branch is opened. Because
CI merges with a merge commit, the local base stays an ancestor of the remote one, and `sync_base` fast-forwards
it at the start of the next run.
"""

from __future__ import annotations

from pathlib import Path

from whenever import Instant

from config.settings import settings
from tools.clock import file_stamp
from tools.process import CommandFailedError, run_in_root


class PublishError(RuntimeError):
    """A git or gh step failed; the message names the step and its error output."""


def _checked(step: str, *command: str) -> str:
    try:
        return run_in_root(command).checked()
    except CommandFailedError as failure:
        reason = str(failure)[: settings().publishing.push_error_chars]
        raise PublishError(f"{step} failed: {reason}") from failure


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


def open_issue(title: str, body_file: Path) -> str:
    """Open an issue (a day that stays local: red tests or an open review); its URL or why it was not opened."""
    publishing = settings().publishing
    try:
        url = _checked(
            "gh issue create", publishing.gh, "issue", "create", "--title", title, "--body-file", str(body_file)
        )
    except PublishError as error:
        return f"issue not opened: {error}"
    return f"issue: {url}"
