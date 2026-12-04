"""Submitting answers: AoC's verdict is recorded, a right answer becomes an expected answer, and refusals stay local."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.aoc.conftest import FakeAoc
from tools.answers import Part, load_answers
from tools.aoc import api
from tools.aoc.attempts import AttemptLog, Verdict

DAY = 6
ANSWER_PATH = f"day/{DAY}/answer"
RIGHT_PAGE = "<main><article><p>That's the right answer! You are one gold star closer.</p></article></main>"
TOO_HIGH_PAGE = "<article><p>That's not the right answer; your answer is too high.</p></article>"
TOO_SOON_PAGE = "<article><p>You gave an answer too recently. You have 42s left to wait.</p></article>"
ANSWER = "4711"
LOWER = "4000"
DAY_NAME = "day06"

pytestmark = pytest.mark.usefixtures("scratch_days")


@pytest.mark.functional
def test_right_answer_is_recorded_and_expected(fake_aoc: FakeAoc) -> None:
    """A right answer lands in attempts.json and in answers.json under input.txt, so it becomes a regression test."""
    fake_aoc.pages[ANSWER_PATH] = RIGHT_PAGE
    outcome = api.submit(DAY, Part.TWO, ANSWER)
    assert outcome.verdict is Verdict.RIGHT
    assert [attempt.answer for attempt in AttemptLog(DAY).for_part(Part.TWO)] == [ANSWER]
    assert load_answers(DAY) == {settings().paths.input_file: {Part.TWO.key: ANSWER}}


@pytest.mark.functional
def test_ruled_out_answer_never_reaches_aoc(fake_aoc: FakeAoc) -> None:
    """After "too high", the same or a larger answer is refused locally; AoC was asked exactly once."""
    fake_aoc.pages[ANSWER_PATH] = TOO_HIGH_PAGE
    assert api.submit(DAY, Part.ONE, LOWER).verdict is Verdict.TOO_HIGH
    assert api.submit(DAY, Part.ONE, ANSWER).verdict is Verdict.REJECTED
    assert api.submit(DAY, Part.ONE, LOWER).verdict is Verdict.REJECTED
    assert fake_aoc.paths() == [ANSWER_PATH]
    assert not load_answers(DAY)


@pytest.mark.functional
def test_rate_limit_is_not_recorded(fake_aoc: FakeAoc) -> None:
    """AoC's "answer too recently" carries the wait and leaves no attempt, so the same answer may be sent again."""
    fake_aoc.pages[ANSWER_PATH] = TOO_SOON_PAGE
    outcome = api.submit(DAY, Part.ONE, ANSWER)
    assert outcome.verdict is Verdict.RATE_LIMITED
    assert outcome.detail == "42s"
    assert not AttemptLog(DAY).attempts


@pytest.mark.functional
def test_offline_judges_by_accepted_answer(fake_aoc: FakeAoc) -> None:
    """Offline re-runs judge against the answer AoC accepted and never contact AoC."""
    fake_aoc.pages[ANSWER_PATH] = RIGHT_PAGE
    api.submit(DAY, Part.ONE, ANSWER)
    assert api.submit(DAY, Part.ONE, ANSWER, offline=True).verdict is Verdict.RIGHT
    assert api.submit(DAY, Part.ONE, LOWER, offline=True).verdict is Verdict.WRONG
    assert fake_aoc.paths() == [ANSWER_PATH]


@pytest.mark.functional
def test_cli_submit_reports_the_verdict(
    fake_aoc: FakeAoc, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`aoc submit DAY PART ANSWER` prints the day, part, answer, verdict and how many attempts came before."""
    fake_aoc.pages[ANSWER_PATH] = TOO_HIGH_PAGE
    monkeypatch.setattr("sys.argv", ["aoc", "submit", str(DAY), "p1", ANSWER])
    api.main()
    assert capsys.readouterr().out.strip() == f"{DAY_NAME} p1 {ANSWER}: too high (previous attempts: 0)"
