"""advent-of-code-measure-scaling in process: timings at growing sizes, fitted exponent, budget verdict."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from tools.answers import Part
from tools.runner.launch import FirstLines, Scaling, WithKeyword
from tools.runner.wire import Answered, Crashed, RunOutcome, TimedOut
from tools.verify import scale

DAY = 96
BASE_SIZE = 100
BASE_SECONDS = 0.01
SIZES = "100,200,400"
TARGET_VERDICTS = (
    ("800", 0, "| at steps=800: ~0.64s OK"),
    ("1e4", 1, "| at steps=1e+04: ~1.7m OVER BUDGET → change algorithm"),
)
INPUT_LINES = 400
SLOW_FROM = 200
QUADRATIC_TIMINGS = "100:0.010s 200:0.040s 400:0.160s"


def size_of(scaling: Scaling) -> int:
    """The size a scaled run was asked for: the keyword's value or the line count."""
    match scaling:
        case WithKeyword(assignment=assignment):
            return int(assignment.split("=")[1])
        case FirstLines(count=count):
            return count


def quadratic(day: int, part: Part, filename: str, timeout: float, scaling: Scaling) -> RunOutcome:
    """A part whose runtime grows as n^2: 0.01s at n = 100."""
    seconds = BASE_SECONDS * (size_of(scaling) / BASE_SIZE) ** 2
    return Answered(answer=f"day{day} p{part} {filename}", seconds=min(seconds, timeout))


def crashing(day: int, part: Part, filename: str, timeout: float, scaling: Scaling) -> RunOutcome:
    """A part that crashes at every size."""
    failure = f"boom on day{day} p{part} {filename} {timeout}s {size_of(scaling)}"
    return Crashed(error=failure)


def slow_from_second_size(day: int, part: Part, filename: str, timeout: float, scaling: Scaling) -> RunOutcome:
    """A part that times out from n = 200 on."""
    if size_of(scaling) >= SLOW_FROM:
        return TimedOut()
    return quadratic(day, part, filename, timeout, scaling)


class ScaleStoppedError(Exception):
    """advent-of-code-measure-scaling asked to stop; the exit status is its only argument."""


def stop_scale(status: int) -> None:
    """Stand-in for tools.runtime.exit_with: the status travels up as ScaleStoppedError."""
    raise ScaleStoppedError(status)


def scaled(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    runner: Callable[[int, Part, str, float, Scaling], RunOutcome],
    *arguments: str,
) -> tuple[int, str]:
    """(exit status, printed line) of `advent-of-code-measure-scaling DAY 1 ...arguments`, timed with `runner`."""
    monkeypatch.setattr(scale, "run_scaled", runner)
    monkeypatch.setattr(scale, "exit_with", stop_scale)
    monkeypatch.setattr("sys.argv", ["advent-of-code-measure-scaling", str(DAY), "1", *arguments])
    try:
        scale.main()
    except ScaleStoppedError as stopped:
        return int(stopped.args[0]), capsys.readouterr().out.strip()
    raise AssertionError("advent-of-code-measure-scaling ended without an exit status")


@pytest.mark.functional
def test_keyword_fit_without_target(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """--kw times each value and fits the exponent; with no target there is nothing to extrapolate."""
    status, printed = scaled(monkeypatch, capsys, quadratic, "--kw", f"steps={SIZES}")
    assert (status, printed) == (0, f"steps {QUADRATIC_TIMINGS} | ~O(n^2.0)")


@pytest.mark.functional
@pytest.mark.parametrize(("target", "expected_status", "verdict"), TARGET_VERDICTS)
def test_target_against_budget(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    target: str,
    expected_status: int,
    verdict: str,
) -> None:
    """The fit projects the target's runtime: OK under the budget, a failing OVER BUDGET past it."""
    status, printed = scaled(monkeypatch, capsys, quadratic, "--kw", f"steps={SIZES}", "--target", target)
    assert status == expected_status
    assert printed.endswith(verdict)


@pytest.mark.functional
def test_lines_default_to_the_whole_input(
    project_scratch: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--lines without --target extrapolates to the input's full line count."""
    (project_scratch / "input.txt").write_text("x\n" * INPUT_LINES)
    monkeypatch.setattr(scale, "input_dir", lambda _day: project_scratch)
    status, printed = scaled(monkeypatch, capsys, quadratic, "--lines", "100,200")
    assert status == 0
    assert printed == "lines 100:0.010s 200:0.040s | ~O(n^2.0) | at lines=400: ~0.16s OK"


@pytest.mark.functional
def test_crash_stops_the_fit(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A crash at the first size prints the error with the size and fails."""
    status, printed = scaled(monkeypatch, capsys, crashing, "--kw", f"steps={SIZES}")
    assert status == 1
    assert printed.startswith("scale ERR at steps=100: boom")


@pytest.mark.functional
def test_timeout_ends_the_series(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """The first size over the budget is shown as `>budget` and ends the run; one point is too few to fit."""
    status, printed = scaled(monkeypatch, capsys, slow_from_second_size, "--kw", f"steps={SIZES}", "--budget", "5")
    assert status == 1
    assert printed.startswith("steps 100:0.010s 200:>5s | too fast to fit")
    assert "already too slow" not in printed
