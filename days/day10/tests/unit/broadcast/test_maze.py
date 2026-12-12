"""Unit tests of the maze transitions."""

import pytest

from days.day10.solution.broadcast.maze import Maze, MazeShapeError, mazes_of, predecessors
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit

CORRIDOR_TEXT = "####\n#@S#\n####"
SHARED_TEXT = "######\n#@@SS#\n######"
UNEVEN_TEXT = "####\n#@.#\n####"
NO_MATCHING_TEXT = "######\n#@#@S#\n#.#.S#\n######"
STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
STAY = (0, 1)
CORRIDOR_MAZE = Maze(
    transitions=(STAY, STAY, (0, 0), (1, 1)),
    start=0,
    shelter=1,
)
KEPT = ((0,), (1,))
CORRIDOR_PREDECESSORS = (KEPT, KEPT, (STAY, ()), ((), STAY))
SHAPE_CASES = (
    (UNEVEN_TEXT, "0 shelters for 1 robots"),
    (SHARED_TEXT, "holds 2 robots and 2 shelters"),
    (NO_MATCHING_TEXT, "holds 1 robots and 0 shelters"),
)


def test_corridor_maze() -> None:
    """Blocked broadcasts stay put, open ones move."""
    assert mazes_of(parse_region(CORRIDOR_TEXT)) == (CORRIDOR_MAZE,)


def test_corridor_predecessors() -> None:
    """Predecessors invert the transitions."""
    assert predecessors(CORRIDOR_MAZE) == CORRIDOR_PREDECESSORS


def test_mazes_follow_robot_order() -> None:
    """One maze per robot."""
    mazes = mazes_of(parse_region(STAGGER_TEXT))
    assert tuple(maze.start for maze in mazes) == (0, 0)
    assert tuple(maze.shelter for maze in mazes) == (2, 1)


@pytest.mark.parametrize(("text", "message"), SHAPE_CASES)
def test_bad_maze_shape(text: str, message: str) -> None:
    """Regions that do not split into single mazes are refused."""
    with pytest.raises(MazeShapeError, match=message):
        mazes_of(parse_region(text))
