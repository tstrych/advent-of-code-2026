"""Component tests of the broadcast subpackage on the example."""

import pytest

from days.conftest import DayFiles
from days.day10.solution.broadcast.bound import estimate_for
from days.day10.solution.broadcast.maze import Maze, mazes_of, predecessors
from days.day10.solution.broadcast.search import fewest_broadcasts
from days.day10.solution.reference.broadcast_brute import broadcast_brute_count
from days.day10.solution.region import Region, parse_region
from lib.parsing import blocks

pytestmark = pytest.mark.component

SECOND_REGION_COUNT = 16


def _example_regions(day_files: DayFiles) -> list[Region]:
    return [parse_region(region_text) for region_text in blocks(day_files.text("example1.txt"))]


def _assert_inverse(maze: Maze) -> None:
    positions = list(range(len(maze.transitions[0])))
    for ends, direction_predecessors in zip(maze.transitions, predecessors(maze), strict=True):
        pairs = [
            (predecessor, position) for position, found in enumerate(direction_predecessors) for predecessor in found
        ]
        assert sorted(predecessor for predecessor, _ in pairs) == positions
        assert all(ends[predecessor] == position for predecessor, position in pairs)


def test_predecessors_invert_transitions(day_files: DayFiles) -> None:
    """Every maze's predecessors are the exact inverse."""
    for region in _example_regions(day_files):
        for maze in mazes_of(region):
            _assert_inverse(maze)


def test_estimate_of_second_region(day_files: DayFiles) -> None:
    """Four mazes give six groups and a lower bound."""
    mazes = mazes_of(_example_regions(day_files)[1])
    estimate = estimate_for(mazes)
    start = tuple(maze.start for maze in mazes)
    assert len(estimate.groups) == 6
    assert estimate.covers(start)
    assert estimate.of(start) <= SECOND_REGION_COUNT
    assert estimate.of(tuple(maze.shelter for maze in mazes)) == 0


def test_search_agrees_with_brute(day_files: DayFiles) -> None:
    """A* and the brute force give the puzzle's counts."""
    regions = _example_regions(day_files)
    counts = [fewest_broadcasts(region) for region in regions]
    assert counts == [21, 16, 34]
    assert counts == [broadcast_brute_count(region) for region in regions]
