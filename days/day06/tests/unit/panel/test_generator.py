"""Tests for the random manual generator."""

import random

import pytest

from days.day06.solution import solve
from days.day06.solution.panel.generator import collinear, grid_wires, random_manual

pytestmark = pytest.mark.unit


def test_grid_wires() -> None:
    """A 2 x 2 grid has four wires."""
    expected = [
        (1, 2),
        (1, 3),
        (2, 4),
        (3, 4),
    ]
    assert grid_wires([1, 2, 3, 4], 2) == expected


def test_collinear() -> None:
    """Straight lines are recognised, bends are not."""
    origin = (0, 0)
    assert collinear(origin, (1, 1), (2, 2))
    assert not collinear(origin, (0, 1), (1, 0))


@pytest.mark.parametrize("seed", range(5))
def test_generated_manual_is_solvable(seed: int) -> None:
    """Both solvers agree on a generated manual."""
    puzzle = solve.parse(random_manual(random.Random(seed)))
    assert solve.part2(puzzle) == solve.brute2(puzzle)
