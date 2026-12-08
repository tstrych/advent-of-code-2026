"""Unit cases for the two reference methods, the generator and the brute entry points."""

import random

import pytest

from days.day07.solution import solve
from days.day07.solution.locations.dense import locate_by_least_squares
from days.day07.solution.locations.instructions import parse_instructions
from days.day07.solution.locations.locating import locate_all
from days.day07.solution.locations.reference import generate_text, locate_target
from days.day07.tests.instructions_text import BARREL_ANSWER, EXAMPLE1, GADGET, SHOVEL_ANSWER, position_at

pytestmark = pytest.mark.unit

SEED_COUNT = 20
SEEDS = range(SEED_COUNT)


@pytest.mark.parametrize(
    ("text", "target", "expected"),
    [
        (GADGET, "X", BARREL_ANSWER),
        (EXAMPLE1, "SHOVEL", SHOVEL_ANSWER),
    ],
)
def test_least_squares(text: str, target: str, expected: str) -> None:
    """Dense least squares finds determined locations."""
    assert locate_by_least_squares(parse_instructions(text), target) == position_at(expected)


def test_least_squares_undetermined() -> None:
    """An undetermined location raises LookupError."""
    puzzle = parse_instructions(GADGET)
    with pytest.raises(LookupError, match="R is not determined by 4 instructions"):
        locate_by_least_squares(puzzle, "R")


def test_least_squares_contradiction() -> None:
    """Contradicting instructions raise."""
    puzzle = parse_instructions("A is at 1,2\nA is at 1,3")
    with pytest.raises(ValueError, match="instructions contradict each other when locating A"):
        locate_by_least_squares(puzzle, "A")


@pytest.mark.parametrize(
    ("text", "target", "expected"),
    [
        (EXAMPLE1, "SHOVEL", SHOVEL_ANSWER),
        ("A is +1,+0 from B\nB is +1,+0 from A\nA is at 5,5", "B", "6,5"),
        ("A is +1,+1 from U\nA is at 2,2", "A", "2,2"),
    ],
)
def test_locate_target(text: str, target: str, expected: str) -> None:
    """Depth-first recursion skips cycles and undefined names."""
    assert locate_target(parse_instructions(text), target) == position_at(expected)


def test_locate_target_unusable() -> None:
    """No usable instruction raises."""
    puzzle = parse_instructions("A is +1,+1 from U")
    with pytest.raises(LookupError, match="no usable instruction locates A"):
        locate_target(puzzle, "A")


@pytest.mark.parametrize("seed", SEEDS)
def test_generate_text(seed: int) -> None:
    """Generated inputs hold one gadget and a locatable target."""
    text = generate_text(random.Random(seed))
    puzzle = parse_instructions(text)
    instruction_lines = text.splitlines()
    assert sum(line.startswith("X is between ") for line in instruction_lines) == 1
    assert sum(line.endswith(" from X") for line in instruction_lines) == 1
    assert sum(instruction.location == "X" for instruction in puzzle) == 1
    assert "SHOVEL" in locate_all(puzzle)


def test_brute_entry_points() -> None:
    """Both brute parts answer the literal examples."""
    assert solve.brute1(solve.parse(EXAMPLE1)) == SHOVEL_ANSWER
    assert solve.brute2(solve.parse(GADGET)) == BARREL_ANSWER


def test_gen_entry_point() -> None:
    """The generated text parses to instructions."""
    puzzle = solve.parse(solve.gen(random.Random(0)))
    assert isinstance(puzzle, tuple)
    assert puzzle
