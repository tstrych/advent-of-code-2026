"""advent-of-code-check across days and with --diff: brute-vs-fast entries, --all, a missing day, a usage error."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from tests.verify.checking.harness import (
    CheckRun,
    CheckStoppedError,
    TabledDiff,
    checked,
    checked_day,
    passing_table,
    refuse_usage,
)
from tools.answers import Part
from tools.day_files import input_dir
from tools.runner.wire import Crashed, DiffAgreed, DiffMismatch, TimedOut
from tools.verify import check

EXAMPLES_AND_DIFF = ("--examples", "--diff")
SOLVE_LESS_DAY = 94


@pytest.mark.functional
@pytest.mark.usefixtures("check_day_folder")
def test_diff_outcomes(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """--diff adds `diff.pN ok` or the mismatch note; a mismatch fails the day."""
    diffs = TabledDiff(
        outcomes={
            Part.ONE: DiffAgreed(cases=5),
            Part.TWO: DiffMismatch(note="case 0"),
        }
    )
    monkeypatch.setattr(check, "run_diff", diffs)
    run = checked_day(monkeypatch, capsys, passing_table(), *EXAMPLES_AND_DIFF)
    assert run == CheckRun(1, "day95 FAIL | diff.p1 ok | diff.p2 case 0")


@pytest.mark.functional
@pytest.mark.usefixtures("check_day_folder")
def test_diff_crash_and_silence(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A crashed diff is an ERR; a TODO or timed-out diff adds nothing."""
    diffs = TabledDiff(outcomes={Part.ONE: Crashed(error="bad gen"), Part.TWO: TimedOut()})
    monkeypatch.setattr(check, "run_diff", diffs)
    run = checked_day(monkeypatch, capsys, passing_table(), *EXAMPLES_AND_DIFF)
    assert run == CheckRun(1, "day95 FAIL | diff.p1 ERR bad gen")


@pytest.mark.functional
@pytest.mark.usefixtures("check_day_folder")
def test_all_days_and_a_missing_one(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """--all checks every day folder; a folder without solve.py prints `missing` and fails the run."""
    input_dir(SOLVE_LESS_DAY).mkdir(parents=True)
    status = checked(monkeypatch, passing_table(), "--all", "--examples")
    assert status == 1
    assert capsys.readouterr().out.splitlines() == ["day94 missing", "day95 PASS"]


@pytest.mark.functional
def test_no_day_is_a_usage_error(scratch_days: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Neither a day nor --all: argparse stops with a usage error naming what to give."""
    assert not list(scratch_days.iterdir())
    monkeypatch.setattr(argparse.ArgumentParser, "error", refuse_usage)
    monkeypatch.setattr("sys.argv", ["advent-of-code-check"])
    with pytest.raises(CheckStoppedError, match="give a day or --all"):
        check.main()
