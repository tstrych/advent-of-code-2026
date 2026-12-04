"""The two things the review loop reads from the repository: the gate's verdict and the day's changes.

The gate is `prek run --all-files` (`settings().pipeline.gate_command`, the default pre-commit stage): lock check,
guard, gitleaks, aoc-lint and aoc-test, exactly what a commit would run. The day's changes are the diff of the
working tree against HEAD for days/dayNN plus the day's new (untracked, not ignored) files, which the reviewer reads.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

from config.settings import project_root, settings
from tools.common import day_dir


@dataclass(frozen=True)
class GateRun:
    """One run of the whole gate: green or not, and the tail of its output."""

    green: bool
    output: str


def run_gate() -> GateRun:
    """Run the gate from scratch; red when it exits non-zero or times out."""
    pipeline = settings().pipeline
    try:
        completed = subprocess.run(
            list(pipeline.gate_command),
            cwd=project_root(),
            capture_output=True,
            text=True,
            timeout=pipeline.gate_timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return GateRun(green=False, output=f"the gate timed out after {pipeline.gate_timeout_s:.0f}s")
    output = (completed.stdout + completed.stderr).strip()[-pipeline.gate_output_chars :]
    return GateRun(green=completed.returncode == 0, output=output)


def _git(*arguments: str) -> str:
    completed = subprocess.run(
        [settings().publishing.git, *arguments], cwd=project_root(), capture_output=True, text=True, check=False
    )
    return completed.stdout.strip()


def day_changes(day: int) -> str:
    """The day's tracked diff against HEAD and its new files, as one block of prompt text."""
    folder = str(day_dir(day).relative_to(project_root()))
    diff = _git("diff", "HEAD", "--", folder) or "(no changes to tracked files)"
    new_files = _git("ls-files", "--others", "--exclude-standard", "--", folder).splitlines()
    listed = "\n".join(f"- {path}" for path in new_files) or "- none"
    return f"{diff}\n\nNew files:\n{listed}"
