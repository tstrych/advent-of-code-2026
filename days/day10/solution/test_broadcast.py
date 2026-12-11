"""Tests for the part 2 broadcast search."""

import pytest

from days.day10.solution.broadcast.bound import estimate_for, group_bound
from days.day10.solution.broadcast.maze import MazeShapeError, mazes_of, predecessors
from days.day10.solution.broadcast.search import NoBroadcastError, fewest_broadcasts
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit

CORRIDOR = "####\n#@S#\n####"
OPPOSED = "#######\n#@S#S@#\n#######"


def test_mazes_of_builds_transitions() -> None:
    """A blocked move keeps the position."""
    maze = mazes_of(parse_region(CORRIDOR))[0]
    assert (maze.start, maze.shelter) == (0, 1)
    unmoved = (0, 1)
    assert maze.transitions == (unmoved, unmoved, (0, 0), (1, 1))


def test_predecessors_invert_transitions() -> None:
    """A position can have several predecessors."""
    maze = mazes_of(parse_region(CORRIDOR))[0]
    assert predecessors(maze)[3] == ((), (0, 1))


def test_mazes_of_rejects_shared_maze() -> None:
    """Two robots in one maze are refused."""
    with pytest.raises(MazeShapeError, match="2 robots"):
        mazes_of(parse_region("######\n#@@SS#\n######"))


def test_bound_zero_at_shelter_formation() -> None:
    """The bound counts broadcasts to the shelter formation."""
    bound = group_bound(mazes_of(parse_region(CORRIDOR)))
    assert bound == {(1,): 0, (0,): 1}


def test_estimate_covers_and_measures() -> None:
    """A single maze forms its own group."""
    estimate = estimate_for(mazes_of(parse_region(CORRIDOR)))
    assert estimate.groups == ((0,),)
    assert estimate.covers((0,))
    assert estimate.of((0,)) == 1


@pytest.mark.parametrize(
    ("text", "broadcasts"),
    [
        (CORRIDOR, 1),
        (
            "###################\n#@#...#@....#@....#\n#.#.#.#.###.#.#####\n#...#.#.#.#.#.#...#\n"
            "#.#####.#.#.#.#.#.#\n#....S#...#S#...#S#\n###################",
            21,
        ),
    ],
)
def test_fewest_broadcasts(text: str, broadcasts: int) -> None:
    """Known regions need their known number of broadcasts."""
    assert fewest_broadcasts(parse_region(text)) == broadcasts


def test_impossible_region_is_rejected() -> None:
    """Robots that can never be sheltered together are reported."""
    with pytest.raises(NoBroadcastError, match="robots"):
        fewest_broadcasts(parse_region(OPPOSED))
