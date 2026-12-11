"""Checks on regions and formations shared by the property tests."""

from days.day10.solution.broadcast.bound import Bound, Formation
from days.day10.solution.broadcast.maze import Maze
from days.day10.solution.matching import NoMatchingError, region_cost
from days.day10.solution.reference.brute import NoPlacementError, placement_cost
from days.day10.solution.region import Region, distances_from


def _moved_formations(group: tuple[Maze, ...], formation: Formation) -> list[Formation]:
    transitions_by_maze = zip(*(maze.transitions for maze in group), strict=True)
    paired = (zip(direction_transitions, formation, strict=True) for direction_transitions in transitions_by_maze)
    return [tuple(ends[position] for ends, position in pairs) for pairs in paired]


def assert_one_broadcast_closer(group: tuple[Maze, ...], bound: Bound, formation: Formation) -> None:
    """The best broadcast from the formation is exactly one closer."""
    reached = [bound[moved] for moved in _moved_formations(group, formation) if moved in bound]
    assert min(reached) == bound[formation] - 1


def slowest_alone(region: Region) -> int:
    """The largest robot-shelter distance of a region of single-robot mazes."""
    slowest = 0
    for robot in region.robots:
        reached = distances_from(region.walkable, robot)
        slowest = max(slowest, *(reached[shelter] for shelter in region.shelters if shelter in reached))
    return slowest


def costs_by_matching(region: Region) -> list[int]:
    """The matching cost, or nothing when no matching exists."""
    try:
        return [region_cost(region)]
    except NoMatchingError:
        return []


def costs_by_placement(region: Region) -> list[int]:
    """The brute-force cost, or nothing when the placement is never reached."""
    try:
        return [placement_cost(region)]
    except NoPlacementError:
        return []
