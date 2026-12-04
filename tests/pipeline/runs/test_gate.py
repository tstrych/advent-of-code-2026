"""The review loop's two reads of the repository: the gate's verdict and the day's changes, with no real git or prek."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pytest

from config.settings import settings
from tools.pipeline.review.gate import GateRun, day_changes, run_gate
from tools.process import Completed, Expired

pytestmark = pytest.mark.unit

DAY = 3
DIFF = "diff --git a/days/day03/solution/solve.py b/days/day03/solution/solve.py\n+    return 7"
NEW_FILE = "days/day03/solution/grid.py"


def gate_exiting(status: int, output: str) -> Completed:
    """The gate command, finished with `status` and `output` on stdout."""
    return Completed(settings().pipeline.gate_command, status, output, "")


@dataclass(frozen=True)
class PlannedRun:
    """A stand-in for run_in_root_within returning `run` whatever the command."""

    run: Completed | Expired

    def __call__(self, _command: Sequence[str], _timeout_s: float) -> Completed | Expired:
        """The planned run."""
        return self.run


def gate_with(monkeypatch: pytest.MonkeyPatch, run: Completed | Expired) -> GateRun:
    """run_gate with the gate command's run replaced by `run`."""
    monkeypatch.setattr("tools.pipeline.review.gate.run_in_root_within", PlannedRun(run))
    return run_gate()


def test_passing_gate_is_green(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exit 0 is green, with the stripped output."""
    assert gate_with(monkeypatch, gate_exiting(0, "  all passed\n")) == GateRun(green=True, output="all passed")


def test_failing_gate_is_red_with_its_tail(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-zero exit is red and keeps only the last gate_output_chars of the output."""
    keep = settings().pipeline.gate_output_chars
    padding = "y" * keep
    run = gate_with(monkeypatch, gate_exiting(1, f"{padding}aoc-lint....Failed"))
    assert not run.green
    assert run.output.endswith("aoc-lint....Failed")
    assert len(run.output) == keep


def test_timed_out_gate_is_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """A gate killed at its limit is red and says how long it ran."""
    timeout = settings().pipeline.gate_timeout_s
    run = gate_with(monkeypatch, Expired(settings().pipeline.gate_command, timeout))
    assert run == GateRun(green=False, output=f"the gate timed out after {timeout:.0f}s")


@dataclass(frozen=True)
class DiffGit:
    """A stand-in for git(): `diff` for `git diff`, `untracked` for `git ls-files`."""

    diff: str
    untracked: str

    def __call__(self, *arguments: str) -> Completed:
        """The planned output of this git command."""
        stdout = self.diff if arguments[0] == "diff" else self.untracked
        return Completed(("git", *arguments), 0, stdout, "")


def test_changes_list_diff_and_new_files(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tracked diff comes first, then every new file as a list item."""
    monkeypatch.setattr("tools.pipeline.review.gate.git", DiffGit(DIFF, f"{NEW_FILE}\n"))
    assert day_changes(DAY) == f"{DIFF}\n\nNew files:\n- {NEW_FILE}"


def test_no_changes_are_said_plainly(monkeypatch: pytest.MonkeyPatch) -> None:
    """With nothing changed, the reviewer reads that there is no diff and no new file."""
    monkeypatch.setattr("tools.pipeline.review.gate.git", DiffGit("", ""))
    assert day_changes(DAY) == "(no changes to tracked files)\n\nNew files:\n- none"
