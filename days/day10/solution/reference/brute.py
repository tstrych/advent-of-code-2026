"""Brute-force reference: BFS over robot placements, and random small regions."""

import random
from collections.abc import Iterator

from days.day10.solution import constants
from days.day10.solution.reference.drafting import draft_text, random_paths
from days.day10.solution.region import Cell, Region
from lib.grid import neighbors4
from lib.search import bfs

type Placement = frozenset[Cell]


class NoPlacementError(ValueError):
    """The shelter placement is never reached from the start placement."""


def _next_placements(walkable: frozenset[Cell], placement: Placement) -> Iterator[Placement]:
    for robot in placement:
        for near in neighbors4(robot):
            if near in walkable and near not in placement:
                yield placement - {robot} | {near}


def placement_cost(region: Region) -> int:
    """Fewest moves from the start placement to the shelter placement."""
    wanted = frozenset(region.shelters)
    moves = bfs(
        frozenset(region.robots),
        lambda placement: _next_placements(region.walkable, placement),
        lambda placement: placement == wanted,
    )
    if wanted not in moves:
        message = f"robots at {region.robots}: the shelter placement {region.shelters} is never reached"
        raise NoPlacementError(message)
    return moves[wanted]


def _random_interior(rng: random.Random) -> dict[Cell, str]:
    rows = range(1, constants.RANDOM_HEIGHT + 1)
    cols = range(1, constants.RANDOM_WIDTH + 1)
    interior = [(row, col) for row in rows for col in cols]
    count = rng.randint(constants.FEWEST_ROBOTS, constants.MOST_ROBOTS)
    paths: list[Cell] = []
    while len(paths) < 2 * count:
        paths = random_paths(rng, interior)
    cells = dict.fromkeys(paths, constants.PATH)
    chosen = rng.sample(paths, 2 * count)
    cells.update(dict.fromkeys(chosen[:count], constants.ROBOT))
    cells.update(dict.fromkeys(chosen[count:], constants.SHELTER))
    return cells


def random_region_text(rng: random.Random) -> str:
    """A random small region; some robot-shelter pairs may be unreachable."""
    cells = _random_interior(rng)
    return draft_text(cells, constants.RANDOM_HEIGHT + 2, constants.RANDOM_WIDTH + 2)
