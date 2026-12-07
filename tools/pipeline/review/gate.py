"""The two things the review loop reads from the repository: the gate's verdict and the day's changes.

The gate is `prek run --all-files` (`settings().pipeline.gate_command`, the default pre-commit stage): lock check,
guard, gitleaks, advent-of-code-lint and advent-of-code-test, exactly what a commit would run. It runs in a scratch git
worktree of HEAD that holds only the reviewed day's working copy, so another day left unpublished in this checkout never
fails it. The worktree uses this checkout's virtual environment without syncing it (UV_NO_SYNC) and imports its own code
(PYTHONPATH), so the environment is never reinstalled. The day's changes are the diff of the working tree against HEAD
for days/dayNN plus the day's new (untracked, not ignored) files, which the reviewer reads.
"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from config.settings import project_root, repo_relative, settings
from tools.day_files import day_dir
from tools.process import Expired, git, run_in_folder_with
from tools.runtime import python_executable


@dataclass(frozen=True)
class GateRun:
    """One run of the whole gate: green or not, and the tail of its output."""

    green: bool
    output: str


@contextmanager
def day_worktree(day: int) -> Iterator[Path]:
    """A scratch worktree of HEAD with the day's working copy (inputs included) in place of its committed folder."""
    testing = settings().testing
    scratch_root = project_root() / testing.scratch_root
    scratch_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=testing.scratch_prefix, dir=scratch_root) as scratch:
        worktree = Path(scratch)
        git("worktree", "add", "--detach", "--force", str(worktree), "HEAD")
        try:
            copied = worktree / repo_relative(day_dir(day))
            shutil.rmtree(copied, ignore_errors=True)
            skipped = shutil.ignore_patterns(*settings().lint.skipped_dirs)
            shutil.copytree(day_dir(day), copied, ignore=skipped)
            yield worktree
        finally:
            git("worktree", "remove", "--force", str(worktree))


def worktree_environment(worktree: Path) -> dict[str, str]:
    """This checkout's virtual environment, never synced, importing the worktree's code."""
    environment = Path(python_executable()).parent.parent
    return {
        "UV_NO_SYNC": "1",
        "UV_PROJECT_ENVIRONMENT": str(environment),
        "VIRTUAL_ENV": str(environment),
        "PYTHONPATH": str(worktree),
    }


def run_gate(day: int) -> GateRun:
    """Run the gate from scratch on HEAD plus the day; red when it exits non-zero or times out."""
    pipeline = settings().pipeline
    with day_worktree(day) as worktree:
        environment = worktree_environment(worktree)
        completed = run_in_folder_with(pipeline.gate_command, worktree, pipeline.gate_timeout_s, environment)
    if isinstance(completed, Expired):
        return GateRun(green=False, output=f"the gate timed out after {pipeline.gate_timeout_s:.0f}s")
    output = completed.output.strip()[-pipeline.gate_output_chars :]
    return GateRun(green=completed.succeeded, output=output)


def day_changes(day: int) -> str:
    """The day's tracked diff against HEAD and its new files, as one block of prompt text."""
    folder = repo_relative(day_dir(day))
    diff = git("diff", "HEAD", "--", folder).stdout.strip() or "(no changes to tracked files)"
    new_files = git("ls-files", "--others", "--exclude-standard", "--", folder).stdout.strip().splitlines()
    listed = "\n".join(f"- {path}" for path in new_files) or "- none"
    return f"{diff}\n\nNew files:\n{listed}"
