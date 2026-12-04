"""Acceptance tests: every puzzle example matches its expected answers."""

from typing import Final

import pytest

from days.conftest import DayFiles
from days.day03.solution import solve

pytestmark = pytest.mark.acceptance

EXAMPLE_COUNT: Final = 7


@pytest.mark.parametrize("part", [1, 2])
@pytest.mark.parametrize(
    "name",
    [f"example{number}.txt" for number in range(1, EXAMPLE_COUNT + 1)],
)
def test_example(day_files: DayFiles, name: str, part: int) -> None:
    """The expected answer of the example is reproduced."""
    puzzle = solve.parse(day_files.text(name))
    solver = {1: solve.part1, 2: solve.part2}[part]
    expected = day_files.answers()[name][f"p{part}"]
    assert str(solver(puzzle)) == str(expected)
