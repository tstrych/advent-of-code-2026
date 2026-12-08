"""Literal text through parse and the parts."""

import pytest

from days.day07.solution import solve
from days.day07.solution.locations.locating import locate_all

pytestmark = pytest.mark.functional

BARREL_ONLY = "A is +2,+0 from X\nX is between A and C\nC is at 0,0"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("SHOVEL is at 3,4", "3,4"),
        ("SHOVEL is -1,+2 from A\nA is at 5,5", "4,7"),
        ("SHOVEL is between A and B\nA is at 0,0\nB is at 4,-6", "2,-3"),
        ("SHOVEL is +0,+0 from NOWHERE\nSHOVEL is at 7,7", "7,7"),
    ],
)
def test_part1(text: str, expected: str) -> None:
    """Part 1 locates the target."""
    assert solve.part1(solve.parse(text)) == expected


def test_part1_unlocatable() -> None:
    """A missing target raises."""
    puzzle = solve.parse("A is at 0,0")
    with pytest.raises(LookupError, match="SHOVEL cannot be located from 1 instructions"):
        solve.part1(puzzle)


def test_part1_odd_midpoint() -> None:
    """A fractional target raises."""
    puzzle = solve.parse("SHOVEL is between A and B\nA is at 0,0\nB is at 1,0")
    with pytest.raises(ValueError, match="midpoint of SHOVEL is not integral: 1,0"):
        solve.part1(puzzle)


def test_part2_fixed_barrel() -> None:
    """A barrel given directly is returned."""
    assert solve.part2(solve.parse("X is at 1,1")) == "1,1"


def test_part2_needs_the_system() -> None:
    """Forward passes cannot locate this barrel."""
    puzzle = solve.parse(BARREL_ONLY)
    assert solve.part2(puzzle) == "2,0"
    assert "X" not in locate_all(puzzle)
    with pytest.raises(LookupError):
        solve.part1(puzzle)


def test_both_parts_on_one_puzzle() -> None:
    """Each part answers its own target."""
    puzzle = solve.parse("SHOVEL is at 3,4\nX is between SHOVEL and B\nB is at 5,6")
    assert solve.part2(puzzle) == "4,5"
    assert solve.part1(puzzle) == "3,4"


def test_part2_undetermined() -> None:
    """A missing barrel raises."""
    puzzle = solve.parse("A is at 1,1")
    with pytest.raises(LookupError, match="X is not determined by 1 instructions"):
        solve.part2(puzzle)


def test_part2_contradiction() -> None:
    """Contradicting instructions raise."""
    puzzle = solve.parse("X is at 1,1\nX is at 2,1")
    with pytest.raises(ValueError, match="instructions contradict each other"):
        solve.part2(puzzle)
