"""A* over formations for the fewest broadcasts of a region."""

import heapq
from collections.abc import Iterator

from days.day10.solution.broadcast.bound import Estimate, Formation, estimate_for
from days.day10.solution.broadcast.maze import Maze, mazes_of
from days.day10.solution.region import Region


class NoBroadcastError(ValueError):
    """No sequence of broadcasts shelters every robot."""


def _following(mazes: tuple[Maze, ...], formation: Formation) -> Iterator[Formation]:
    transitions_by_maze = (maze.transitions for maze in mazes)
    for direction_transitions in zip(*transitions_by_maze, strict=True):
        paired = zip(direction_transitions, formation, strict=True)
        yield tuple(ends[position] for ends, position in paired)


def _improves(broadcasts_so_far: dict[Formation, int], formation: Formation, broadcasts: int) -> bool:
    return formation not in broadcasts_so_far or broadcasts < broadcasts_so_far[formation]


def _closed_formations(
    mazes: tuple[Maze, ...],
    estimate: Estimate,
    start: Formation,
) -> Iterator[tuple[Formation, int]]:
    broadcasts_so_far = {start: 0}
    frontier = [(estimate.of(start), 0, start)]
    closed: set[Formation] = set()
    while frontier:
        _, broadcasts, formation = heapq.heappop(frontier)
        if formation in closed:
            continue
        closed.add(formation)
        yield formation, broadcasts
        further = broadcasts + 1
        for moved in _following(mazes, formation):
            if _improves(broadcasts_so_far, moved, further) and estimate.covers(moved):
                broadcasts_so_far[moved] = further
                priority = further + estimate.of(moved)
                heapq.heappush(frontier, (priority, further, moved))


def fewest_broadcasts(region: Region) -> int:
    """Fewest broadcasts until every robot is on its shelter at the same moment."""
    mazes = mazes_of(region)
    estimate = estimate_for(mazes)
    start = tuple(maze.start for maze in mazes)
    shelter_formation = tuple(maze.shelter for maze in mazes)
    if estimate.covers(start):
        for formation, broadcasts in _closed_formations(mazes, estimate, start):
            if formation == shelter_formation:
                return broadcasts
    message = f"robots at {region.robots} can never all be on a shelter together"
    raise NoBroadcastError(message)
