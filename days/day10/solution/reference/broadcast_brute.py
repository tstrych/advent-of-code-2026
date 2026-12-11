"""Brute-force reference for part 2: BFS over robot cells, and random maze regions."""

import random
from collections.abc import Iterator

from days.day10.solution import constants
from days.day10.solution.reference.drafting import draft_text, random_paths
from days.day10.solution.region import Cell, Region, distances_from
from lib.search import bfs

type Robots = tuple[Cell, ...]


class NoBroadcastPlacementError(ValueError):
    """No sequence of broadcasts puts the robots on the shelter placement."""


def _after_broadcast(walkable: frozenset[Cell], robots: Robots, offset: tuple[int, int]) -> Iterator[Cell]:
    occupied = frozenset(robots)
    for row, col in robots:
        target = (row + offset[0], col + offset[1])
        yield target if target in walkable and target not in occupied else (row, col)


def _next_robots(walkable: frozenset[Cell], robots: Robots) -> Iterator[Robots]:
    for offset in constants.OFFSETS:
        yield tuple(_after_broadcast(walkable, robots, offset))


def broadcast_brute_count(region: Region) -> int:
    """Fewest broadcasts, by BFS over where all the robots are."""
    wanted = frozenset(region.shelters)
    counts = bfs(
        region.robots,
        lambda robots: _next_robots(region.walkable, robots),
        lambda robots: frozenset(robots) == wanted,
    )
    for robots, broadcasts in counts.items():
        if frozenset(robots) == wanted:
            return broadcasts
    message = f"robots at {region.robots}: the shelter placement {region.shelters} is never reached"
    raise NoBroadcastPlacementError(message)


def _random_maze_cells(rng: random.Random) -> dict[Cell, str]:
    side = range(constants.MAZE_SIDE)
    interior = [(row, col) for row in side for col in side]
    while True:
        paths = random_paths(rng, interior)
        if len(paths) < 2:
            continue
        robot, shelter = rng.sample(paths, 2)
        reached = distances_from(frozenset(paths), robot)
        if shelter in reached:
            cells = dict.fromkeys(reached, constants.PATH)
            return cells | {robot: constants.ROBOT, shelter: constants.SHELTER}


def _placed(maze_cells: dict[Cell, str], left: int) -> dict[Cell, str]:
    shifted: dict[Cell, str] = {}
    for (row, col), mark in maze_cells.items():
        shifted[row + 1, col + left] = mark
    return shifted


def random_maze_region_text(rng: random.Random) -> str:
    """Small mazes side by side, each with one robot and one reachable shelter."""
    count = rng.randint(constants.FEWEST_MAZES, constants.MOST_MAZES)
    stride = constants.MAZE_SIDE + 1
    cells: dict[Cell, str] = {}
    for maze_number in range(count):
        cells.update(_placed(_random_maze_cells(rng), 1 + maze_number * stride))
    return draft_text(cells, constants.MAZE_SIDE + 2, 1 + count * stride)
