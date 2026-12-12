"""The scratch toy day and the stand-ins advent-of-code-check runs against: no solution runs, no real input is read."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from typing import NamedTuple

import pytest

from config.settings import settings
from lib.records import Record
from tools.answers import Answers, Part, save_answers
from tools.day_files import input_dir, solution_files
from tools.runner.wire import Answered, DiffOutcome, RunOutcome, Todo
from tools.verify import check

CHECK_DAY = 95
EXAMPLE = "example1.txt"
BLANK_EXAMPLE = "example2.txt"
REAL = "input.txt"
FIRST = Part.ONE.key
SECONDS = 0.25
EXAMPLE_ANSWER = 10
REAL_ANSWER = 42

type OutcomeKey = tuple[str, str]
type OutcomeTable = Mapping[OutcomeKey, RunOutcome]


class CheckRun(NamedTuple):
    """What one advent-of-code-check invocation ended with: its exit status and its printed lines."""

    status: int
    printed: str


class CheckStoppedError(Exception):
    """advent-of-code-check asked to stop; the exit status is its only argument."""


def stop_check(status: int) -> None:
    """Stand-in for tools.runtime.exit_with: the status travels up as CheckStoppedError."""
    raise CheckStoppedError(status)


def refuse_usage(parser: argparse.ArgumentParser, message: str) -> None:
    """Stand-in for ArgumentParser.error: the usage message travels up as CheckStoppedError."""
    raise CheckStoppedError(f"{parser.prog}: {message}")


def part_one_table(example: RunOutcome, real: RunOutcome) -> OutcomeTable:
    """Part 1's outcome on the example and on the real input; part 2 not done."""
    table: dict[OutcomeKey, RunOutcome] = {(EXAMPLE, FIRST): example, (REAL, FIRST): real}
    return frozendict(table)


def passing_table() -> OutcomeTable:
    """Part 1 right on the example and on the real input; part 2 not done."""
    return part_one_table(
        Answered(answer=str(EXAMPLE_ANSWER), seconds=SECONDS), Answered(answer=str(REAL_ANSWER), seconds=SECONDS)
    )


def scaffold_check_day(day: int) -> None:
    """A day folder with solve.py, a filled example, a blank example, the real input and its answers."""
    solve = solution_files(day).solve
    solve.parent.mkdir(parents=True)
    solve.write_text("")
    folder = input_dir(day)
    folder.mkdir(parents=True)
    (folder / EXAMPLE).write_text("1 2 3 4\n")
    (folder / BLANK_EXAMPLE).write_text("\n")
    (folder / REAL).write_text("toy\n")
    answers: Answers = {EXAMPLE: {FIRST: EXAMPLE_ANSWER}, BLANK_EXAMPLE: {FIRST: 3}, REAL: {FIRST: REAL_ANSWER}}
    save_answers(day, answers)


class TabledRunner(Record):
    """A run_part stand-in answering from `table` by (file, part key); anything missing is TODO."""

    table: OutcomeTable

    def __call__(self, day: int, part: Part, filename: str, timeout: float) -> RunOutcome:
        """The tabled outcome of this part on this file."""
        assert day >= CHECK_DAY - 1, f"day {day} was never scaffolded"
        assert timeout > 0, f"timeout {timeout} must be positive"
        return self.table.get((filename, part.key), Todo())


class TabledDiff(Record):
    """A run_diff stand-in answering each part from `outcomes`."""

    outcomes: Mapping[Part, DiffOutcome]

    def __call__(self, day: int, part: Part, timeout: float) -> DiffOutcome:
        """The tabled diff outcome of this part."""
        assert (day, timeout) == (CHECK_DAY, settings().limits.diff_timeout_s)
        return self.outcomes[part]


def checked(monkeypatch: pytest.MonkeyPatch, table: OutcomeTable, *arguments: str) -> int:
    """Exit status of `advent-of-code-check ...arguments` with parts answering from `table`."""
    monkeypatch.setattr(check, "run_part", TabledRunner(table=table))
    monkeypatch.setattr(check, "exit_with", stop_check)
    monkeypatch.setattr("sys.argv", ["advent-of-code-check", *arguments])
    try:
        check.main()
    except CheckStoppedError as stopped:
        return int(stopped.args[0])
    raise AssertionError("advent-of-code-check ended without an exit status")


def checked_day(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    table: OutcomeTable,
    *flags: str,
) -> CheckRun:
    """(exit status, printed lines) of `advent-of-code-check CHECK_DAY ...flags`."""
    status = checked(monkeypatch, table, str(CHECK_DAY), *flags)
    return CheckRun(status, capsys.readouterr().out.strip())
