"""answers.json and attempts.json round-trip through their real files, in a throwaway day folder."""

from __future__ import annotations

import pytest
from whenever import Instant

from config.settings import settings
from tests.conftest import DayReservations
from tools.answers import Answers, AnswersFormatError, Part, PartKeyError, load_answers, save_answers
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
        writer.record(Part.ONE, "100", Outcome(Verdict.TOO_HIGH))
        writer.record(Part.ONE, "42", Outcome(Verdict.RIGHT))
        reread = AttemptLog(day).attempts
        assert reread == writer.attempts
        verdicts = [(attempt.answer, attempt.verdict) for attempt in reread]
        assert verdicts == [("100", Verdict.TOO_HIGH), ("42", Verdict.RIGHT)]

    def test_row_stores_verdict_and_detail(self) -> None:
        """The stored row keeps the verdict and its detail apart and reads back as the same attempt."""
        attempt = Attempt(
            part=Part.TWO,
            answer="7",
            verdict=Verdict.WRONG,
            detail="remark",
            at=Instant.parse_iso("2026-12-01T06:00:00Z"),
        )
        row = attempt.model_dump(mode="json")
        assert (row["verdict"], row["detail"]) == (Verdict.WRONG, "remark")
        assert Attempt.model_validate(row) == attempt


class TestPart:
    """Part: the answers.json key and the text the CLIs accept."""

    @pytest.mark.parametrize(
        ("text", "part"),
        [
            ("1", Part.ONE),
            ("2", Part.TWO),
            ("p1", Part.ONE),
            ("p2", Part.TWO),
        ],
    )
    def test_from_text(self, text: str, part: Part) -> None:
        """Both spellings name the part; its key is the answers.json one."""
        assert Part.from_text(text) is part
        assert part.key == f"p{part.value}"

    @pytest.mark.parametrize("text", ["3", "0", "p", "two", "-1"])
    def test_other_text_raises(self, text: str) -> None:
        """Anything else is a PartKeyError naming the text."""
        with pytest.raises(PartKeyError, match=repr(text)):
            Part.from_text(text)
