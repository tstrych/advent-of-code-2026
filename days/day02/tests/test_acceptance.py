"""Acceptance tests: every puzzle example matches its expected answers."""

from typing import Final

import pytest

from days.conftest import DayFiles
from days.day02.solution import solve

pytestmark = pytest.mark.acceptance

EXAMPLE_COUNT: Final = 8


@pytest.mark.parametrize(
    "name",
    [f"example{number}.txt" for number in range(1, EXAMPLE_COUNT + 1)],
)
def test_example(day_files: DayFiles, name: str) -> None:
    """Each expected part of the example is reproduced."""
    puzzle = solve.parse(day_files.text(name))
    solvers = {"p1": solve.part1, "p2": solve.part2}
    for part, answer in day_files.answers()[name].items():
        assert str(solvers[part](puzzle)) == str(answer)
