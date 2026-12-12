"""The cold-read eval: the reader's prompt hides the expected answers, and its answers are scored against them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import settings
from tools.ops.readme import cold_read

LISTED = (
    cold_read.Question(ask="Which command checks a day?", expect=("advent-of-code-check",)),
    cold_read.Question(ask="Who plans and who implements?", expect=("opus", "sonnet")),
)


@pytest.mark.unit
def test_answer_needs_every_expected_string() -> None:
    """Case and backticks do not matter; a missing expected string does."""
    both = LISTED[1]
    assert both.answered_by("**Opus** plans, `Sonnet` implements")
    assert not both.answered_by("Opus does everything")


@pytest.mark.unit
def test_missing_and_wrong_answers_are_misses() -> None:
    """Question 1 answered right, question 2 left out: one miss, numbered from 1."""
    missed = cold_read.misses(list(LISTED), {"1": "uv run `advent-of-code-check 4`"})
    assert [miss.number for miss in missed] == [2]
    assert "expected opus + sonnet" in str(missed[0])


@pytest.mark.unit
def test_verdict_compares_with_the_pass_ratio() -> None:
    """All right passes; below settings().readme.cold_read_pass fails and lists the misses."""
    passed, report = cold_read.score_report(2, [])
    assert passed
    assert report == "cold read: 2/2 (100%) pass"
    miss = cold_read.Miss(number=2, question=LISTED[1], answer="not found")
    failed, failing_report = cold_read.score_report(2, [miss])
    assert not failed
    assert failing_report.splitlines() == ["cold read: 1/2 (50%) FAIL", str(miss)]


@pytest.mark.functional
def test_prompt_hides_the_answers() -> None:
    """The reader sees every question, numbered, and the answers file name, never an expected string."""
    asked = cold_read.questions()
    text = cold_read.reader_prompt(asked)
    for number, question in enumerate(asked, start=1):
        assert f"{number}. {question.ask}" in text
    assert settings().readme.cold_read_answers in text
    assert "expect" not in text


@pytest.mark.functional
def test_every_question_has_an_expected_answer() -> None:
    """A question nobody could be scored on is a broken question."""
    asked = cold_read.questions()
    assert asked
    assert all(question.expect for question in asked)


class ColdReadExitedError(Exception):
    """Raised by the stand-in for exit_with, carrying the status."""


def cold_read_exit(status: int) -> None:
    """Stands in for exit_with without ending the test process."""
    raise ColdReadExitedError(status)


@pytest.mark.functional
def test_score_command_exits_by_the_verdict(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """`score ANSWERS` prints the report and exits 1 when too few answers are right."""
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps({"1": "advent-of-code-check"}))
    monkeypatch.setattr(cold_read, "questions", lambda: list(LISTED))
    monkeypatch.setattr(cold_read, "exit_with", cold_read_exit)
    monkeypatch.setattr("sys.argv", ["advent-of-code-cold-read", "score", str(answers)])
    with pytest.raises(ColdReadExitedError, match="1"):
        cold_read.main()
    assert capsys.readouterr().out.startswith("cold read: 1/2 (50%) FAIL")
