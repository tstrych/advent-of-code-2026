"""advent-of-code-test N on a toy day: a suite with every required kind is GREEN; a missing kind turns it RED.

The toy day lives in an isolated project copy (tests/isolation.py), and advent-of-code-test runs inside that copy.
The toy suite reads its example through the `day_files` fixture of days/conftest.py from a nested tests/acceptance/
subpackage (the fixture finds the day at any depth), and also asks for input.txt,
which the toy day does not have: that test is skipped (as on CI), not failed. tests/test_days.py runs with the toy's
suite: its example answer adds one acceptance test, and with no accepted answer its regression test is skipped.
"""

from __future__ import annotations

import pytest

from tests.isolation import IsolatedProject
from tools.answers import save_answers
from tools.day_files import day_dir, day_tests_dir, input_dir, output_files, solution_dir
from tools.kinds import load_summary
from tools.ops.new_day import create_files
from tools.process import Completed

pytestmark = pytest.mark.functional

SUITE_DAY = 96
NESTED_KIND = "acceptance"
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
TOY_PLAN = """## Test plan
### component — not applicable: the toy solution is a single module
### regression — not applicable: no answers were ever submitted
### performance — not applicable: sums of a few numbers run instantly
### contract — not applicable: no invariant worth a contract here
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


def toy_day() -> int:
    """Scaffold the toy day with its solution, example, answers and one test module per required kind."""
    day = SUITE_DAY
    create_files(day)
    (solution_dir(day) / "solve.py").write_text(TOY_SOLVE)
    (input_dir(day) / "example1.txt").write_text(EXAMPLE)
    save_answers(day, {"example1.txt": {"p1": EXAMPLE_SUM}})
    output_files(day).plan.write_text(TOY_PLAN)
    nested = day_tests_dir(day) / NESTED_KIND
    nested.mkdir()
    (nested / "__init__.py").write_text('"""Nested toy tests."""\n')
    for kind, cases in CASES:
        module = HEADER.format(kind=kind)
        folder = nested if kind == NESTED_KIND else day_tests_dir(day)
        (folder / f"test_{kind}.py").write_text(f"{module}\n\n{cases}")
    return day


def advent_of_code_test(project: IsolatedProject, day: int) -> Completed:
    """`advent-of-code-test DAY`, as the hook and the pipeline run it, inside the isolated copy."""
    return project.run("tools.verify.testing", str(day), "-p", "no:randomly")


def test_full_suite_is_green(isolated_project: IsolatedProject) -> None:
    """Every required kind passes and the solution is fully covered: GREEN, exit 0, tests.json says green."""
    day = toy_day()
    completed = advent_of_code_test(isolated_project, day)
    verdict = completed.stdout.strip().splitlines()[-1]
    assert completed.succeeded, completed.stdout
    assert verdict.startswith(
        f"{day_dir(day).name} tests GREEN | unit 1 · functional 1 · acceptance 2/3 · regression 0/1"
    )
    assert verdict.endswith("| coverage 100%")
    assert load_summary(day)["green"]


def test_missing_kind_is_red(isolated_project: IsolatedProject) -> None:
    """Without the fuzz module the suite is RED and says what is missing; tests.json says red."""
    day = toy_day()
    (day_tests_dir(day) / "test_fuzz.py").unlink()
    completed = advent_of_code_test(isolated_project, day)
    assert completed.status == 1
    assert completed.stdout.strip().endswith("| missing fuzz")
    assert not load_summary(day)["green"]
