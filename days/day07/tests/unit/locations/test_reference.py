"""Tests for the depth-first reference and the input generator."""

import random

import pytest

from days.day07.solution.constants import BARREL_TARGET, TARGET
from days.day07.solution.locations.dense import locate_by_least_squares
from days.day07.solution.locations.instructions import parse_instructions
from days.day07.solution.locations.locating import locate_all
from days.day07.solution.locations.reference import generate_text, locate_target
from days.day07.solution.locations.system import determined_position

pytestmark = pytest.mark.unit

SEEDS = 20


def test_locate_target_skips_dead_ends() -> None:
    """Dangling and cyclic instructions are passed over."""
    text = """A is +1,+1 from Z
A is +1,+1 from B
B is -1,-1 from A
B is at 5,5"""
    assert locate_target(parse_instructions(text), "A") == (6, 6)


def test_locate_target_raises_when_unlocatable() -> None:
    """An unlocatable target is an error."""
    instructions = parse_instructions("A is +1,+1 from Z")
    with pytest.raises(LookupError, match="locates A"):
        locate_target(instructions, "A")


@pytest.mark.parametrize("seed", range(SEEDS))
def test_generated_text_locates_the_target(seed: int) -> None:
    """Both locating methods agree on the target of every generated input."""
    instructions = parse_instructions(generate_text(random.Random(seed)))
    assert locate_target(instructions, TARGET) == locate_all(instructions)[TARGET]


@pytest.mark.parametrize("seed", range(SEEDS))
def test_generated_text_hides_the_barrel(seed: int) -> None:
    """The barrel is fixed only by several instructions at once."""
    instructions = parse_instructions(generate_text(random.Random(seed)))
    assert BARREL_TARGET not in locate_all(instructions)
    expected = locate_by_least_squares(instructions, BARREL_TARGET)
    assert determined_position(instructions, BARREL_TARGET) == expected
