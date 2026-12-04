"""aoc-check on a toy day scaffolded from the template: TODO before the part is written, PASS after."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.conftest import DayReservations
from tools.answers import save_answers
from tools.day_files import input_dir, solution_dir
from tools.ops.new_day import create_files
from tools.process import Completed, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.functional

TOY_DAY = 97
TOY_EXAMPLE = "1 2 3\n4\n"
TOY_ANSWER = 10
TOY_SOLVE = '''"""Toy day: part 1 sums every integer of the input."""

from lib.parsing import ints

type Puzzle = list[int]


def parse(text: str) -> Puzzle:
    """All integers of the input."""
    return ints(text)


def part1(puzzle: Puzzle) -> int:
    """Their sum."""
    return sum(puzzle)


def part2(puzzle: Puzzle) -> int:
    """Not part of the toy."""
    raise NotImplementedError(f"part 2 of the toy day ({len(puzzle)} numbers)")
'''


def check_examples(day: int) -> str:
    """The one-line verdict of `aoc-check DAY --examples -v`."""
    command = [python_executable(), "-m", "tools.verify.check", str(day), "--examples", "-v"]
    timeout = settings().limits.example_hang_timeout_s * 2
    completed = run_in_root_within(command, timeout)
    assert isinstance(completed, Completed), f"aoc-check {day} --examples still running after {timeout}s"
    return completed.stdout.strip()


def test_todo_then_pass(throwaway_day: DayReservations) -> None:
    """The scaffold's NotImplementedError shows as TODO; a correct part 1 turns the example into `ok`."""
    day = throwaway_day(TOY_DAY)
    create_files(day)
    (input_dir(day) / "example1.txt").write_text(TOY_EXAMPLE)
    save_answers(day, {"example1.txt": {"p1": TOY_ANSWER}})
    before = check_examples(day)
    assert before.startswith(f"day{day} PASS"), before
    assert "ex1.p1 TODO" in before
    (solution_dir(day) / "solve.py").write_text(TOY_SOLVE)
    after = check_examples(day)
    assert after.startswith(f"day{day} PASS"), after
    assert "ex1.p1 ok" in after
