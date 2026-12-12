"""The test phase's `advent-of-code-test N` run: the tests.json it writes, a crash that writes none, and a timeout.

advent-of-code-test never runs: a stand-in for run_in_root_within plays it, writing tests.json into a scratch day.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from config.settings import settings
from lib.records import Record
from tests.pipeline.fakes import green_summary
from tools.day_files import output_files
from tools.kinds import SuiteSummary
from tools.pipeline.suite.advent_of_code_test import run_advent_of_code_test
from tools.process import Completed, Expired

pytestmark = pytest.mark.component

DAY = 3
RUNNER = "tools.pipeline.suite.advent_of_code_test.run_in_root_within"
CRASH = "ImportError: cannot import name 'part1'"


class FakeAdventOfCodeTest(Record):
    """Plays `advent-of-code-test DAY`: exits `status`, prints CRASH, writes `summary` to tests.json on `writes`."""

    status: int
    summary: SuiteSummary
    writes: bool = True

    def __call__(self, command: Sequence[str], _timeout_s: float) -> Completed:
        """Write the summary (when it writes one) and finish."""
        if self.writes:
            tests_json = output_files(DAY).tests_summary
            tests_json.parent.mkdir(parents=True, exist_ok=True)
            tests_json.write_text(json.dumps(self.summary))
        return Completed(command=tuple(command), status=self.status, stdout="", stderr=CRASH)


def advent_of_code_test_expired(command: Sequence[str], timeout_s: float) -> Expired:
    """advent-of-code-test hit its limit."""
    return Expired(command=tuple(command), timeout_s=timeout_s)


def run_with(monkeypatch: pytest.MonkeyPatch, fake: FakeAdventOfCodeTest) -> SuiteSummary:
    """run_advent_of_code_test with `fake` in place of the subprocess."""
    monkeypatch.setattr(RUNNER, fake)
    return run_advent_of_code_test(DAY)


def test_green_run_reads_tests_json(monkeypatch: pytest.MonkeyPatch, scratch_paths: Path) -> None:
    """A passing run returns the summary it wrote."""
    assert run_with(monkeypatch, FakeAdventOfCodeTest(status=0, summary=green_summary())) == green_summary()
    assert output_files(DAY).tests_summary.is_relative_to(scratch_paths)


@pytest.mark.usefixtures("scratch_paths")
def test_failing_exit_turns_the_summary_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """A green tests.json from a run that exited non-zero is red."""
    summary = run_with(monkeypatch, FakeAdventOfCodeTest(status=1, summary=green_summary()))
    assert not summary["green"]
    assert summary["coverage"] == green_summary()["coverage"]


@pytest.mark.usefixtures("scratch_paths")
def test_stale_tests_json_is_not_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """A tests.json left by an earlier run is deleted first, so a crash shows as "wrote no tests.json"."""
    run_with(monkeypatch, FakeAdventOfCodeTest(status=0, summary=green_summary()))
    summary = run_with(monkeypatch, FakeAdventOfCodeTest(status=1, summary=green_summary(), writes=False))
    assert not summary["green"]
    assert summary["failures"] == [f"advent-of-code-test {DAY} wrote no tests.json: {CRASH}"]


@pytest.mark.usefixtures("scratch_paths")
def test_timeout_is_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """advent-of-code-test killed at the suite timeout gives an empty red summary saying so."""
    monkeypatch.setattr(RUNNER, advent_of_code_test_expired)
    timeout = settings().pipeline.suite_timeout_s
    summary = run_advent_of_code_test(DAY)
    assert summary == {
        "green": False,
        "kinds": {},
        "coverage": 0,
        "failures": [f"advent-of-code-test {DAY} timed out after {timeout:.0f}s"],
    }
