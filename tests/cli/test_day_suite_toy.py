"""aoc-test N on a toy day: a suite with every required kind is GREEN; a missing kind turns it RED.

The toy suite reads its example through the `day_files` fixture of days/conftest.py, and also asks for input.txt,
which the toy day does not have: that test is skipped (as on CI), not failed.
"""

from __future__ import annotations

import subprocess

import pytest

from config.settings import project_root
from tests.conftest import DayReservations
from tools.common import day_dir, input_dir, save_answers, solution_dir
from tools.kinds import load_summary
from tools.ops.new_day import create_files, day_tests_dir
from tools.runtime import python_executable

pytestmark = pytest.mark.functional

SUITE_DAY = 96
EXAMPLE = "1 2\n3 4\n"
EXAMPLE_SUM = 10
TOY_SOLVE = '''"""Toy day: the sum of every integer."""

from lib.parsing import ints

type Puzzle = list[int]


def parse(text: str) -> Puzzle:
    """All integers of the input."""
    return ints(text)


def part1(puzzle: Puzzle) -> int:
    """Their sum."""
    return sum(puzzle)


def part2(puzzle: Puzzle) -> int:
    """Their sum, again."""
    return part1(puzzle)
'''
HEADER = """import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day96.solution.solve import parse, part1

pytestmark = pytest.mark.{kind}
"""
CASES = (
    ("smoke", "def test_parse_returns_numbers() -> None:\n    assert parse('1') == [1]\n"),
    ("unit", "def test_part1_adds() -> None:\n    assert part1([2, 3]) == 5\n"),
    ("functional", "def test_both_parts() -> None:\n    assert part1(parse('4 5')) == 9\n"),
    (
        "acceptance",
        "def test_example(day_files) -> None:\n"
        "    expected = day_files.answers()['example1.txt']['p1']\n"
        "    assert part1(parse(day_files.text('example1.txt'))) == expected\n\n\n"
        "def test_real_input_is_private(day_files) -> None:\n"
        "    assert part1(parse(day_files.text('input.txt'))) >= 0\n",
    ),
    (
        "property",
        "@settings(max_examples=10)\n@given(st.lists(st.integers(0, 9)))\n"
        "def test_sum_of_digits(numbers: list[int]) -> None:\n"
        "    assert part1(parse(' '.join(map(str, numbers)))) == sum(numbers)\n",
    ),
    (
        "fuzz",
        "@settings(max_examples=10)\n@given(st.text(max_size=20))\n"
        "def test_parse_never_raises(text: str) -> None:\n    assert isinstance(parse(text), list)\n",
    ),
)


def toy_day(reservations: DayReservations) -> int:
    """Scaffold the toy day with its solution, example, answers and one test module per required kind."""
    day = reservations(SUITE_DAY)
    create_files(day)
    (solution_dir(day) / "solve.py").write_text(TOY_SOLVE)
    (input_dir(day) / "example1.txt").write_text(EXAMPLE)
    save_answers(day, {"example1.txt": {"p1": EXAMPLE_SUM}})
    for kind, cases in CASES:
        module = HEADER.format(kind=kind)
        (day_tests_dir(day) / f"test_{kind}.py").write_text(f"{module}\n\n{cases}")
    return day


def aoc_test(day: int) -> subprocess.CompletedProcess[str]:
    """`aoc-test DAY`, as the hook and the pipeline run it."""
    command = [python_executable(), "-m", "tools.verify.testing", str(day), "-p", "no:randomly"]
    return subprocess.run(command, cwd=project_root(), capture_output=True, text=True, check=False)


def test_full_suite_is_green(throwaway_day: DayReservations) -> None:
    """Every required kind passes and the solution is fully covered: GREEN, exit 0, tests.json says green."""
    day = toy_day(throwaway_day)
    completed = aoc_test(day)
    verdict = completed.stdout.strip().splitlines()[-1]
    assert completed.returncode == 0, completed.stdout
    assert verdict.startswith(f"{day_dir(day).name} tests GREEN | unit 1 · functional 1 · acceptance 1/2")
    assert verdict.endswith("| coverage 100%")
    assert load_summary(day)["green"]


def test_missing_kind_is_red(throwaway_day: DayReservations) -> None:
    """Without the fuzz module the suite is RED and says what is missing; tests.json says red."""
    day = toy_day(throwaway_day)
    (day_tests_dir(day) / "test_fuzz.py").unlink()
    completed = aoc_test(day)
    assert completed.returncode == 1
    assert completed.stdout.strip().endswith("| missing fuzz")
    assert not load_summary(day)["green"]
