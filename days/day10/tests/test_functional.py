"""Functional tests: literal text through parse and the parts."""

import pytest

from days.day10.solution import solve
from days.day10.solution.broadcast.maze import MazeShapeError
from days.day10.solution.broadcast.search import NoBroadcastError
from days.day10.solution.matching import NoMatchingError

pytestmark = pytest.mark.functional

CORRIDOR_TEXT = "####\n#@S#\n####"
SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"
SHARED_TEXT = "######\n#@@SS#\n######"
OPPOSED_TEXT = "#######\n#@S#S@#\n#######"
NO_MATCHING_TEXT = "######\n#@#@S#\n#.#.S#\n######"
STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
SECOND_TEXT = "#####\n#@.S#\n#####"
TWO_REGIONS_TEXT = f"{CORRIDOR_TEXT}\n\n{SECOND_TEXT}"
HAND_CASES = (
    (CORRIDOR_TEXT, 1, 1),
    (SPLIT_TEXT, 2, 1),
    (STAGGER_TEXT, 3, 3),
    (TWO_REGIONS_TEXT, 2, 2),
)


@pytest.mark.parametrize(("text", "moves", "broadcasts"), HAND_CASES)
def test_both_parts(text: str, moves: int, broadcasts: int) -> None:
    """Answers worked out by hand."""
    puzzle = solve.parse(text)
    assert solve.part1(puzzle) == moves
    assert solve.part2(puzzle) == broadcasts


def test_two_regions_are_parsed() -> None:
    """A blank line separates regions."""
    assert len(solve.parse(TWO_REGIONS_TEXT)) == 2


def test_shared_maze() -> None:
    """Part 1 solves it, part 2 refuses the shape."""
    puzzle = solve.parse(SHARED_TEXT)
    assert solve.part1(puzzle) == 4
    with pytest.raises(MazeShapeError):
        solve.part2(puzzle)


def test_opposed_mazes() -> None:
    """Part 1 solves it, part 2 finds no broadcasts."""
    puzzle = solve.parse(OPPOSED_TEXT)
    assert solve.part1(puzzle) == 2
    with pytest.raises(NoBroadcastError):
        solve.part2(puzzle)


def test_no_matching() -> None:
    """Part 1 refuses an unmatchable region."""
    with pytest.raises(NoMatchingError):
        solve.part1(solve.parse(NO_MATCHING_TEXT))


@pytest.mark.parametrize(("text", "expected"), [(STAGGER_TEXT, 3), (TWO_REGIONS_TEXT, 2)])
def test_brutes(text: str, expected: int) -> None:
    """The references agree with the hand results."""
    puzzle = solve.parse(text)
    assert solve.brute1(puzzle) == expected
    assert solve.brute2(puzzle) == expected
