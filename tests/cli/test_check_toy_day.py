"""advent-of-code-check on a toy day scaffolded from the template in a project copy: TODO first, PASS after."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.isolation import IsolatedProject
from tools.answers import save_answers
from tools.day_files import input_dir, solution_dir
from tools.ops.new_day import create_files
from tools.process import Completed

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


def check_examples(project: IsolatedProject, day: int) -> str:
    """The one-line verdict of `advent-of-code-check DAY --examples -v`, run inside the isolated copy."""
    timeout = settings().limits.example_hang_timeout_s * 2
    completed = project.run_within(timeout, "tools.verify.check", str(day), "--examples", "-v")
    assert isinstance(completed, Completed), f"advent-of-code-check {day} --examples still running after {timeout}s"
    return completed.stdout.strip()


def test_todo_then_pass(isolated_project: IsolatedProject) -> None:
    """The scaffold's NotImplementedError shows as TODO; a correct part 1 turns the example into `ok`."""
    day = TOY_DAY
    create_files(day)
    (input_dir(day) / "example1.txt").write_text(TOY_EXAMPLE)
    save_answers(day, {"example1.txt": {"p1": TOY_ANSWER}})
    before = check_examples(isolated_project, day)
    assert before.startswith(f"day{day} PASS"), before
    assert "ex1.p1 TODO" in before
    (solution_dir(day) / "solve.py").write_text(TOY_SOLVE)
    after = check_examples(isolated_project, day)
    assert after.startswith(f"day{day} PASS"), after
    assert "ex1.p1 ok" in after
