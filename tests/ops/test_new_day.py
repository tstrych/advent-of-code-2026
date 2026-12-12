"""advent-of-code-new-day DAY: the scaffold is created once; input and puzzle are fetched only with a session."""

from __future__ import annotations

import json

import pytest
from pydantic import Field

from lib.records import MutableRecord
from tools.day_files import input_files, output_files, solution_files
from tools.ops import new_day
from tools.website import api, cookie

DAY = 7
FAKE_COOKIE = "fake-session-cookie"
DAY_FOLDER = "days/day07"


class FetchSpy(MutableRecord):
    """Stands in for api.fetch_input / api.fetch_puzzle: records what was fetched, writes the puzzle like the site."""

    fetched: list[str] = Field(default_factory=list)

    def input(self, day: int) -> None:
        """Record the input fetch."""
        self.fetched.append(f"input {day}")

    def puzzle(self, day: int) -> None:
        """Record the puzzle fetch and save a puzzle.md."""
        self.fetched.append(f"puzzle {day}")
        input_files(day).puzzle.write_text("## --- Day ---\n")


def scaffold_without_session() -> str:
    """Stands in for find_session when nothing is configured."""
    raise cookie.NoSessionError("no Advent of Code session")


@pytest.fixture
def fetches(monkeypatch: pytest.MonkeyPatch) -> FetchSpy:
    """The Advent of Code fetches replaced by a spy; the session lookup finds a fake cookie."""
    spy = FetchSpy()
    monkeypatch.setattr(api, "fetch_input", spy.input)
    monkeypatch.setattr(api, "fetch_puzzle", spy.puzzle)
    monkeypatch.setattr(cookie, "find_session", lambda: FAKE_COOKIE)
    return spy


@pytest.mark.functional
@pytest.mark.usefixtures("scratch_days")
def test_scaffold_fetches_input_and_puzzle_once(fetches: FetchSpy, capsys: pytest.CaptureFixture[str]) -> None:
    """The first run creates the files and fetches both; the second creates nothing and skips the existing puzzle."""
    new_day.scaffold(DAY)
    new_day.scaffold(DAY)
    assert fetches.fetched == [f"input {DAY}", f"puzzle {DAY}", f"input {DAY}"]
    printed = capsys.readouterr().out.splitlines()
    assert "solution/solve.py" in printed[0]
    assert printed[-1] == f"{DAY_FOLDER}: created nothing (exists)"


@pytest.mark.functional
@pytest.mark.usefixtures("scratch_days")
def test_without_session_nothing_is_fetched(
    fetches: FetchSpy, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """With no session the scaffold is still made, and the message says where to save the input by hand."""
    monkeypatch.setattr(cookie, "find_session", scaffold_without_session)
    new_day.scaffold(DAY)
    assert not fetches.fetched
    assert solution_files(DAY).solve.exists()
    assert str(input_files(DAY).real_input) in capsys.readouterr().out


@pytest.mark.functional
@pytest.mark.usefixtures("scratch_days")
def test_cli_scaffolds_from_the_templates(fetches: FetchSpy, monkeypatch: pytest.MonkeyPatch) -> None:
    """`advent-of-code-new-day DAY` fills the templates with the two-digit day and writes an answers.json of nulls."""
    monkeypatch.setattr("sys.argv", ["advent-of-code-new-day", str(DAY)])
    new_day.main()
    assert solution_files(DAY).solve.read_text().startswith('"""Day 07 ')
    answers = json.loads(output_files(DAY).answers.read_text())
    assert all(part is None for parts in answers.values() for part in parts.values())
    assert fetches.fetched
