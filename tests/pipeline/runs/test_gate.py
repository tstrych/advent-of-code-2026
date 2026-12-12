"""The review loop's two reads of the repository: the gate's verdict and the day's changes, with no real git or prek."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path

import pytest

from config.settings import project_root, settings
from lib.records import Record
from tools.pipeline.review.gate import GateRun, day_changes, run_gate, worktree_environment
from tools.process import Completed, Expired
from tools.runtime import python_executable

pytestmark = pytest.mark.unit

DAY = 3
DIFF = "diff --git a/days/day03/solution/solve.py b/days/day03/solution/solve.py\n+    return 7"
NEW_FILE = "days/day03/solution/grid.py"


def gate_exiting(status: int, output: str) -> Completed:
    """The gate command, finished with `status` and `output` on stdout."""
    return Completed(command=settings().pipeline.gate_command, status=status, stdout=output, stderr="")


class PlannedRun(Record):
    """A stand-in for run_in_folder_with returning `run` whatever the command."""

    run: Completed | Expired

    def __call__(
        self, _command: Sequence[str], _folder: Path, _timeout_s: float, _variables: Mapping[str, str]
    ) -> Completed | Expired:
        """The planned run."""
        return self.run


@contextmanager
def no_worktree(_day: int) -> Iterator[Path]:
    """A stand-in for day_worktree that creates nothing."""
    yield Path(settings().testing.scratch_root)


def gate_with(monkeypatch: pytest.MonkeyPatch, run: Completed | Expired) -> GateRun:
    """run_gate with no worktree and the gate command's run replaced by `run`."""
    monkeypatch.setattr("tools.pipeline.review.gate.day_worktree", no_worktree)
    monkeypatch.setattr("tools.pipeline.review.gate.run_in_folder_with", PlannedRun(run=run))
    return run_gate(DAY)


def test_passing_gate_is_green(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exit 0 is green, with the stripped output."""
    assert gate_with(monkeypatch, gate_exiting(0, "  all passed\n")) == GateRun(green=True, output="all passed")


def test_failing_gate_is_red_with_its_tail(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-zero exit is red and keeps only the last gate_output_chars of the output."""
    keep = settings().pipeline.gate_output_chars
    padding = "y" * keep
    run = gate_with(monkeypatch, gate_exiting(1, f"{padding}advent-of-code-lint....Failed"))
    assert not run.green
    assert run.output.endswith("advent-of-code-lint....Failed")
    assert len(run.output) == keep


def test_timed_out_gate_is_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """A gate killed at its limit is red and says how long it ran."""
    timeout = settings().pipeline.gate_timeout_s
    run = gate_with(monkeypatch, Expired(command=settings().pipeline.gate_command, timeout_s=timeout))
    assert run == GateRun(green=False, output=f"the gate timed out after {timeout:.0f}s")


class DiffGit(Record):
    """A stand-in for git(): `diff` for `git diff`, `untracked` for `git ls-files`."""

    diff: str
    untracked: str

    def __call__(self, *arguments: str) -> Completed:
        """The planned output of this git command."""
        stdout = self.diff if arguments[0] == "diff" else self.untracked
        return Completed(command=("git", *arguments), status=0, stdout=stdout, stderr="")


def test_changes_list_diff_and_new_files(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tracked diff comes first, then every new file as a list item."""
    monkeypatch.setattr("tools.pipeline.review.gate.git", DiffGit(diff=DIFF, untracked=f"{NEW_FILE}\n"))
    assert day_changes(DAY) == f"{DIFF}\n\nNew files:\n- {NEW_FILE}"


def test_no_changes_are_said_plainly(monkeypatch: pytest.MonkeyPatch) -> None:
    """With nothing changed, the reviewer reads that there is no diff and no new file."""
    monkeypatch.setattr("tools.pipeline.review.gate.git", DiffGit(diff="", untracked=""))
    assert day_changes(DAY) == "(no changes to tracked files)\n\nNew files:\n- none"


def test_environment_never_syncs_the_venv() -> None:
    """Uv never syncs (so the shared venv is not reinstalled) and imports resolve to the worktree first."""
    worktree = project_root() / settings().testing.scratch_root / "gate"
    environment = worktree_environment(worktree)
    venv = str(Path(python_executable()).parent.parent)
    assert environment == {
        "UV_NO_SYNC": "1",
        "UV_PROJECT_ENVIRONMENT": venv,
        "VIRTUAL_ENV": venv,
        "PYTHONPATH": str(worktree),
    }
