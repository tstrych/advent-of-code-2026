"""Every expected answer in days/dayNN/output/answers.json, checked by running the day's solution in-process."""

from __future__ import annotations

import importlib
from collections.abc import Callable, Iterator
from typing import NamedTuple

import pytest

from config.settings import project_root, settings
from lib.answer import Answer
from tools.answers import Part, load_answers
from tools.day_files import day_dir, input_dir
from tools.runner.launch import solution_module


class AnswerCase(NamedTuple):
    """One expected answer: which day, input file and part, and the value AoC wants."""

    day: int
    filename: str
    part: Part
    expected: Answer

    @property
    def label(self) -> str:
        """Readable test id, e.g. day02-example3.txt-p1."""
        folder, part = day_dir(self.day).name, self.part.key
        return f"{folder}-{self.filename}-{part}"


def day_numbers() -> list[int]:
    """Days that have a folder, in order."""
    days_root = project_root() / settings().paths.days
    return sorted(int(folder.name.removeprefix("day")) for folder in days_root.glob("day[0-9][0-9]"))


def day_cases(day: int) -> Iterator[AnswerCase]:
    """The expected answers recorded for one day."""
    for filename, parts in load_answers(day).items():
        for part_key, expected in parts.items():
            yield AnswerCase(day, filename, Part.from_text(part_key), expected)


ANSWER_CASES = tuple(case for day in day_numbers() for case in day_cases(day))


def answer_param(case: AnswerCase) -> pytest.ParameterSet:
    """An accepted real-input answer is a regression pin; an example answer is the puzzle's acceptance test."""
    is_input = case.filename == settings().paths.input_file
    kind = pytest.mark.regression if is_input else pytest.mark.acceptance
    return pytest.param(case, id=case.label, marks=kind)


@pytest.mark.parametrize("case", [answer_param(case) for case in ANSWER_CASES])
def test_answer(case: AnswerCase) -> None:
    """The solution's answer for this file and part equals the recorded one (JSON nulls are never cases)."""
    puzzle_file = input_dir(case.day) / case.filename
    if not puzzle_file.exists():
        pytest.skip(f"{puzzle_file.relative_to(project_root())} missing: puzzle data is private and git-ignored")
    solution = importlib.import_module(solution_module(case.day))
    parse: Callable[[str], object] = solution.parse
    solve: Callable[[object], object] = getattr(solution, f"part{case.part}")
    assert str(solve(parse(puzzle_file.read_text()))) == str(case.expected)
