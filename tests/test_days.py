"""Every expected answer in days/dayNN/output/answers.json, checked by running the day's solution in-process.

This module is the one implementation of a day's acceptance tests (each example answer) and regression tests (each
accepted real-input answer); days do not repeat them. The whole suite checks every day; `aoc-test N` runs this module
with `--answers-day N`, so those tests count towards day N's required kinds and coverage.
"""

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

    @property
    def is_real_input(self) -> bool:
        """The answer for input.txt (accepted by AoC), not for an example."""
        return self.filename == settings().paths.input_file


def day_numbers() -> list[int]:
    """Days that have a folder, in order."""
    days_root = project_root() / settings().paths.days
    return sorted(int(folder.name.removeprefix("day")) for folder in days_root.glob("day[0-9][0-9]"))


def day_cases(day: int) -> Iterator[AnswerCase]:
    """The expected answers recorded for one day."""
    for filename, parts in load_answers(day).items():
        for part_key, expected in parts.items():
            yield AnswerCase(day, filename, Part.from_text(part_key), expected)


def chosen_days(config: pytest.Config) -> list[int]:
    """The days named by --answers-day, or every day folder when none is named."""
    named: list[int] = config.getoption(settings().testing.answers_day_option)
    return named or day_numbers()


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    """Example answers feed test_example_answer, real-input answers test_accepted_answer, for the chosen days."""
    cases = [case for day in chosen_days(metafunc.config) for case in day_cases(day)]
    wanted = {"example_case": False, "accepted_case": True}
    for argument, real_input in wanted.items():
        if argument in metafunc.fixturenames:
            picked = [case for case in cases if case.is_real_input == real_input]
            metafunc.parametrize(argument, picked, ids=[case.label for case in picked])


def solved(case: AnswerCase) -> str:
    """The solution's answer for this case's file and part, as text; skips when the private file is absent."""
    puzzle_file = input_dir(case.day) / case.filename
    if not puzzle_file.exists():
        pytest.skip(f"{puzzle_file.relative_to(project_root())} missing: puzzle data is private and git-ignored")
    solution = importlib.import_module(solution_module(case.day))
    parse: Callable[[str], object] = solution.parse
    solve: Callable[[object], object] = getattr(solution, f"part{case.part}")
    return str(solve(parse(puzzle_file.read_text())))


@pytest.mark.acceptance
def test_example_answer(example_case: AnswerCase) -> None:
    """The puzzle's example gives the answer the puzzle states (JSON nulls are never cases)."""
    assert solved(example_case) == str(example_case.expected)


@pytest.mark.regression
def test_accepted_answer(accepted_case: AnswerCase) -> None:
    """The real input still gives the answer AoC accepted."""
    assert solved(accepted_case) == str(accepted_case.expected)
