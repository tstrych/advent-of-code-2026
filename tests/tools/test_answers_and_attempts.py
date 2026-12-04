"""answers.json and attempts.json round-trip through their real files, in a throwaway day folder."""

from __future__ import annotations

import pytest
from whenever import Instant

from config.settings import settings
from tests.conftest import DayReservations
from tools.answers import Answers, AnswersFormatError, load_answers, save_answers
from tools.aoc.attempts import Attempt, AttemptLog, Outcome, Verdict
from tools.day_files import output_dir

pytestmark = pytest.mark.component

FILES_DAY = 98


def sample_answers() -> Answers:
    """An int, a string and a file with one part only."""
    return {"example1.txt": {"p1": 16, "p2": "abc"}, "input.txt": {"p1": "3585"}}


class TestAnswersFile:
    """tools.answers.save_answers / load_answers."""

    def test_round_trip(self, throwaway_day: DayReservations) -> None:
        """What is saved is what is loaded, ints stay ints and strings stay strings."""
        day = throwaway_day(FILES_DAY)
        save_answers(day, sample_answers())
        assert load_answers(day) == sample_answers()

    def test_nulls_and_missing_file(self, throwaway_day: DayReservations) -> None:
        """A JSON null means no expectation; no file means no answers."""
        day = throwaway_day(FILES_DAY)
        assert not load_answers(day)
        output_dir(day).mkdir(parents=True)
        answers_file = output_dir(day) / settings().paths.answers_file
        answers_file.write_text('{"input.txt": {"p1": null, "p2": 7}}\n')
        assert load_answers(day) == {"input.txt": {"p2": 7}}

    def test_wrong_shape_is_reported(self, throwaway_day: DayReservations) -> None:
        """A file that is not {file: {part: answer}} raises AnswersFormatError naming the file."""
        day = throwaway_day(FILES_DAY)
        output_dir(day).mkdir(parents=True)
        (output_dir(day) / settings().paths.answers_file).write_text('{"input.txt": [1, 2]}\n')
        with pytest.raises(AnswersFormatError, match=r"input\.txt"):
            load_answers(day)


class TestAttemptsFile:
    """tools.aoc.attempts.AttemptLog on disk."""

    def test_round_trip(self, throwaway_day: DayReservations) -> None:
        """Recorded attempts come back in order from a fresh log of the same day."""
        day = throwaway_day(FILES_DAY)
        writer = AttemptLog(day)
        writer.record(1, "100", Outcome(Verdict.TOO_HIGH))
        writer.record(1, "42", Outcome(Verdict.RIGHT))
        reread = AttemptLog(day).attempts
        assert reread == writer.attempts
        verdicts = [(attempt.answer, attempt.verdict) for attempt in reread]
        assert verdicts == [("100", Verdict.TOO_HIGH), ("42", Verdict.RIGHT)]

    def test_row_keeps_the_result_key(self) -> None:
        """The stored row uses "result" for the verdict, as the existing files do."""
        attempt = Attempt(part=2, answer="7", verdict=Verdict.WRONG, at=Instant.parse_iso("2026-12-01T06:00:00Z"))
        assert attempt.to_row()["result"] == Verdict.WRONG
        assert Attempt.from_row(attempt.to_row()) == attempt
