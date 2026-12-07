"""Wire distances over a light wiring, and the corners and centre they reveal."""

from collections.abc import Callable

import deal

from days.day06.solution.constants import CORNER_COUNT, CORNER_DEGREE
from days.day06.solution.panel.wiring import Light, Wiring
from lib.search import bfs


def start_is_wired(wiring: Wiring, start: Light) -> bool:
    """Whether the search starts on a light of the wiring."""
    return start in wiring


def centre_is_wired(wiring: Wiring, **returned: Light) -> bool:
    """Whether the centre, passed by deal as `result=`, is a light of the wiring."""
    return returned["result"] in wiring


@deal.pre(start_is_wired)
def distances_from(wiring: Wiring, start: Light) -> dict[Light, int]:
    """Number of wires between `start` and every reachable light."""
    return bfs(start, wiring.__getitem__)


def is_corner(wiring: Wiring) -> Callable[[Light], bool]:
    """Predicate telling whether a light is wired to exactly two others."""
    return lambda light: len(wiring[light]) == CORNER_DEGREE


def find_corners(wiring: Wiring) -> tuple[Light, ...]:
    """The four lights wired to exactly two others, sorted."""
    corners = tuple(sorted(filter(is_corner(wiring), wiring)))
    if len(corners) != CORNER_COUNT:
        raise ValueError(f"found {len(corners)} corners, expected {CORNER_COUNT}")
    return corners


@deal.ensure(centre_is_wired)
def centre_light(wiring: Wiring) -> Light:
    """The light equally far from all four corners."""
    corner_distances = [distances_from(wiring, corner) for corner in find_corners(wiring)]
    target = max(corner_distances[0].values()) // 2
    candidates = [light for light in wiring if all(distances[light] == target for distances in corner_distances)]
    if len(candidates) != 1:
        raise ValueError(f"expected exactly one centre light, found {candidates}")
    return candidates[0]
