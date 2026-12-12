"""tools/runner/launch.py: the runner's command line per kind of run, and how its exit is read back."""

from __future__ import annotations

import json
from collections.abc import Sequence

import pytest
from pydantic import Field

from lib.records import MutableRecord
from tools.answers import Part
from tools.process import Completed, Expired
from tools.runner import launch, wire

DAY = 96
TIMEOUT_S = 2.5
EXAMPLE = "example1.txt"
LINE_COUNT = 50
ANSWER_SECONDS = 0.25
ANSWER_LINE = json.dumps({"ans": "42", "seconds": ANSWER_SECONDS})
SINGLE_DIGIT_DAY = 5
SCALINGS = (
    (launch.WithKeyword(assignment="steps=10"), ["--kw", "steps=10"]),
    (launch.FirstLines(count=LINE_COUNT), ["--lines", "50"]),
)
AGREED_LINE = json.dumps({"diff": wire.DiffVerdict.AGREED, "cases": 3, "seconds": 0.1})
LONG_ERROR_LINES = 10


class ScriptedRunner(MutableRecord):
    """Stand-in for run_in_root_within: answers every command with one outcome and records what it ran."""

    finished: Completed | Expired
    commands: list[list[str]] = Field(default_factory=list)
    timeouts: list[float] = Field(default_factory=list)

    def __call__(self, command: Sequence[str], timeout_s: float) -> Completed | Expired:
        """Record the command and its time limit, then return the scripted outcome."""
        self.commands.append(list(command))
        self.timeouts.append(timeout_s)
        return self.finished

    def flags(self) -> list[str]:
        """The arguments after `-m tools.verify.run` of the one command run."""
        command = self.commands[-1]
        return command[command.index("tools.verify.run") + 1 :]


def exited(status: int, stdout: str, stderr: str) -> Completed:
    """A runner that ran to its end."""
    return Completed(command=("python",), status=status, stdout=stdout, stderr=stderr)


def scripted_runner(monkeypatch: pytest.MonkeyPatch, finished: Completed | Expired) -> ScriptedRunner:
    """Launch runs its commands through a ScriptedRunner answering `finished`."""
    runner = ScriptedRunner(finished=finished)
    monkeypatch.setattr(launch, "run_in_root_within", runner)
    return runner


@pytest.mark.unit
def test_module_path_of_a_day() -> None:
    """Day numbers are zero-padded; solve is the default module."""
    assert launch.solution_module(DAY) == f"days.day{DAY}.solution.solve"
    assert launch.solution_module(SINGLE_DIGIT_DAY, "explore") == "days.day05.solution.explore"


@pytest.mark.unit
def test_first_lines_from_the_command_line() -> None:
    """`--lines 50` is FirstLines(50)."""
    assert launch.FirstLines.from_text(str(LINE_COUNT)) == launch.FirstLines(count=LINE_COUNT)


@pytest.mark.component
def test_part_run_reads_its_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    """run_part runs the part on the file in run mode within the timeout, and reads the answer line."""
    runner = scripted_runner(monkeypatch, exited(0, f"noise\n{ANSWER_LINE}\n", ""))
    assert launch.run_part(
        DAY,
        Part.ONE,
        EXAMPLE,
        TIMEOUT_S,
    ) == wire.Answered(answer="42", seconds=ANSWER_SECONDS)
    assert runner.flags() == [str(DAY), "1", EXAMPLE, "--mode", "run"]
    assert runner.timeouts == [TIMEOUT_S]


@pytest.mark.component
@pytest.mark.parametrize(("scaling", "flags"), SCALINGS)
def test_scaled_run_passes_its_scaling(
    monkeypatch: pytest.MonkeyPatch,
    scaling: launch.Scaling,
    flags: list[str],
) -> None:
    """A keyword becomes --kw, a line cut --lines, after the run-mode arguments."""
    runner = scripted_runner(monkeypatch, exited(0, ANSWER_LINE, ""))
    launch.run_scaled(DAY, Part.TWO, EXAMPLE, TIMEOUT_S, scaling)
    assert runner.flags() == [str(DAY), "2", EXAMPLE, "--mode", "run", *flags]


@pytest.mark.component
def test_diff_run_reads_the_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    """run_diff runs diff mode with no input file and reads the agreed verdict."""
    runner = scripted_runner(monkeypatch, exited(0, AGREED_LINE, ""))
    assert launch.run_diff(DAY, Part.ONE, TIMEOUT_S) == wire.DiffAgreed(cases=3)
    assert runner.flags() == [str(DAY), "1", "-", "--mode", "diff"]


@pytest.mark.component
def test_killed_runner_timed_out(monkeypatch: pytest.MonkeyPatch) -> None:
    """A runner killed at its limit is TimedOut, whatever it printed."""
    scripted_runner(monkeypatch, Expired(command=("python",), timeout_s=TIMEOUT_S))
    assert launch.run_part(DAY, Part.ONE, EXAMPLE, TIMEOUT_S) == wire.TimedOut()


@pytest.mark.component
def test_crash_keeps_the_stderr_tail(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-zero exit is Crashed with the last stderr lines joined, the traceback's head left out."""
    stderr = "\n".join(f"frame {number}" for number in range(LONG_ERROR_LINES))
    scripted_runner(monkeypatch, exited(1, "", f"{stderr}\nValueError: bad\n"))
    outcome = launch.run_part(DAY, Part.ONE, EXAMPLE, TIMEOUT_S)
    assert outcome == wire.Crashed(error="frame 8 / frame 9 / ValueError: bad")


@pytest.mark.component
def test_silent_crash_is_still_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """A crash with no stderr at all reads as `?` rather than an empty error."""
    scripted_runner(monkeypatch, exited(1, "", "  \n"))
    assert launch.run_part(DAY, Part.ONE, EXAMPLE, TIMEOUT_S) == wire.Crashed(error="?")
