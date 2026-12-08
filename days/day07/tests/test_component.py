"""Each solution module's functions working together."""

import random

import pytest

from days.day07.solution.locations.dense import locate_by_least_squares
from days.day07.solution.locations.instructions import parse_instructions
from days.day07.solution.locations.locating import locate_all
from days.day07.solution.locations.reference import generate_text, locate_target
from days.day07.solution.locations.system import determined_position
from days.day07.tests.instructions_text import THIRDS, known_positions, position_at

pytestmark = pytest.mark.component

SEEDS = range(10)


@pytest.mark.parametrize(("target", "expected"), [("X", "2,4"), ("A", "1,2")])
def test_system_through_fractions(target: str, expected: str) -> None:
    """Elimination passes through fractions and lands on integers."""
    assert determined_position(parse_instructions(THIRDS), target) == position_at(expected)


def test_system_fractional_result() -> None:
    """A fractional result raises."""
    puzzle = parse_instructions(THIRDS.replace("D is at 3,6", "D is at 1,0"))
    with pytest.raises(ValueError, match="position of X is not integral: 2/3,0"):
        determined_position(puzzle, "X")


def test_locating_reverse_order() -> None:
    """Instructions listed in reverse dependency order are all located."""
    text = "SHOVEL is between M and N\nN is -2,-2 from M\nM is +2,+2 from O\nO is at 1,1"
    expected = known_positions(O="1,1", M="3,3", N="1,1", SHOVEL="2,2")
    assert locate_all(parse_instructions(text)) == expected


@pytest.mark.parametrize("seed", SEEDS)
def test_reference_against_passes(seed: int) -> None:
    """Depth-first agrees on the target and cannot reach the barrel."""
    puzzle = parse_instructions(generate_text(random.Random(seed)))
    known = locate_all(puzzle)
    assert locate_target(puzzle, "SHOVEL") == known["SHOVEL"]
    assert "X" not in known
    with pytest.raises(LookupError):
        locate_target(puzzle, "X")


@pytest.mark.parametrize("seed", SEEDS)
def test_dense_against_system(seed: int) -> None:
    """Least squares agrees with exact elimination."""
    puzzle = parse_instructions(generate_text(random.Random(seed)))
    for target in ("X", "SHOVEL"):
        assert locate_by_least_squares(puzzle, target) == determined_position(puzzle, target)
