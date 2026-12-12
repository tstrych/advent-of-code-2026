"""advent-of-code-check part outcomes: ok, unverified, FAIL, SLOW, ERR and TODO entries on the day line."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.verify.checking.harness import (
    REAL,
    SECONDS,
    CheckRun,
    OutcomeKey,
    checked_day,
    part_one_table,
    passing_table,
)
from tools.answers import Part
from tools.runner.wire import Answered, Crashed, RunOutcome, TimedOut, Todo

pytestmark = pytest.mark.usefixtures("check_day_folder")

TIMEOUT_S = 30
REAL_OK = "in.p1 ok 0.25s"


@pytest.mark.functional
def test_all_correct_passes_quietly(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Examples that pass stay silent, the real input shows ok, a TODO part 2 without an answer is left out."""
    run = checked_day(monkeypatch, capsys, passing_table())
    assert run == CheckRun(0, f"day95 PASS | {REAL_OK}")


@pytest.mark.functional
def test_verbose_shows_passes(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """-v prints the passing example and the TODO too; the blank example is never run."""
    run = checked_day(monkeypatch, capsys, passing_table(), "-v")
    assert run == CheckRun(0, f"day95 PASS | ex1.p1 ok 0.25s | {REAL_OK} | in.p2 TODO")


@pytest.mark.functional
def test_unrecorded_answer_is_unverified(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A real-input part without a recorded answer shows `=X?` and does not fail the day."""
    second = (REAL, Part.TWO.key)
    table: dict[OutcomeKey, RunOutcome] = {**passing_table(), second: Answered(answer="7", seconds=SECONDS)}
    run = checked_day(monkeypatch, capsys, frozendict(table))
    assert run == CheckRun(0, f"day95 PASS | {REAL_OK} | in.p2=7? 0.25s")


@pytest.mark.functional
def test_wrong_answers_fail(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A wrong example and a wrong real answer each print FAIL with both values and exit 1."""
    table = part_one_table(Answered(answer="11", seconds=SECONDS), Answered(answer="41", seconds=SECONDS))
    run = checked_day(monkeypatch, capsys, table)
    assert run == CheckRun(1, "day95 FAIL | ex1.p1 FAIL got 11 want 10 | in.p1 FAIL got 41 want 42")


@pytest.mark.functional
def test_slow_and_crash_fail(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A hang shows SLOW with the example's limit, a crash ERR with its error."""
    table = part_one_table(TimedOut(), Crashed(error="boom"))
    run = checked_day(monkeypatch, capsys, table, "--timeout", str(TIMEOUT_S))
    limit = min(TIMEOUT_S, settings().limits.example_hang_timeout_s)
    assert run == CheckRun(1, f"day95 FAIL | ex1.p1 SLOW >{limit:g}s | in.p1 ERR boom")


@pytest.mark.functional
def test_examples_only_skips_the_input(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """--examples never runs the real input, so its wrong answer cannot fail the day."""
    table = part_one_table(Todo(), Answered(answer="0", seconds=SECONDS))
    run = checked_day(monkeypatch, capsys, table, "--examples")
    assert run == CheckRun(0, "day95 PASS | ex1.p1 TODO")
