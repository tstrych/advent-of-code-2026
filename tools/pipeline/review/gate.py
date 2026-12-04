"""The two things the review loop reads from the repository: the gate's verdict and the day's changes.

The gate is `prek run --all-files` (`settings().pipeline.gate_command`, the default pre-commit stage): lock check,
guard, gitleaks, aoc-lint and aoc-test, exactly what a commit would run. The day's changes are the diff of the
working tree against HEAD for days/dayNN plus the day's new (untracked, not ignored) files, which the reviewer reads.
"""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import project_root, settings
from tools.day_files import day_dir
from tools.process import Expired, run_in_root, run_in_root_within


@dataclass(frozen=True)
class GateRun:
    """One run of the whole gate: green or not, and the tail of its output."""

    green: bool
    output: str


def run_gate() -> GateRun:
    """Run the gate from scratch; red when it exits non-zero or times out."""
    pipeline = settings().pipeline
    completed = run_in_root_within(pipeline.gate_command, pipeline.gate_timeout_s)
    if isinstance(completed, Expired):
        return GateRun(green=False, output=f"the gate timed out after {pipeline.gate_timeout_s:.0f}s")
    output = completed.output.strip()[-pipeline.gate_output_chars :]
    return GateRun(green=completed.succeeded, output=output)


def _git(*arguments: str) -> str:
    return run_in_root([settings().publishing.git, *arguments]).stdout.strip()


def day_changes(day: int) -> str:
    """The day's tracked diff against HEAD and its new files, as one block of prompt text."""
    folder = str(day_dir(day).relative_to(project_root()))
    diff = _git("diff", "HEAD", "--", folder) or "(no changes to tracked files)"
    new_files = _git("ls-files", "--others", "--exclude-standard", "--", folder).splitlines()
    listed = "\n".join(f"- {path}" for path in new_files) or "- none"
    return f"{diff}\n\nNew files:\n{listed}"
