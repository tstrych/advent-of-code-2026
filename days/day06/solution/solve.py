"""Day 06 entry point — see output/PLAN.md."""

import random

from days.day06.solution.panel.distances import centre_light, distances_from, find_corners
from days.day06.solution.panel.generator import random_manual
from days.day06.solution.panel.orientation import (
    Orientation,
    grid_layout,
    layout_from,
    neighbour_corners,
    place,
    shifted_query,
)
from days.day06.solution.panel.placement import (
    Manual,
    Point,
    default_placement,
    format_point,
    parse_placement,
)
from days.day06.solution.panel.wiring import Light, parse_wiring
from lib.answer import Answer
from lib.parsing import blocks

type Puzzle = Manual


def parse(text: str) -> Puzzle:
    """Turn the raw input into the wiring and what to place in it."""
    wiring_block, *rest = blocks(text)
    if len(rest) > 1:
        extra = len(rest) - 1
        raise ValueError(f"found {extra} extra blocks, expected at most 2 blocks")
    placement = parse_placement(rest[0]) if rest else default_placement()
    return Manual(wiring=parse_wiring(wiring_block), placement=placement)


def part1(puzzle: Puzzle) -> Answer:
    """The light exactly in the middle of the grid."""
    return centre_light(puzzle.wiring)


def part2(puzzle: Puzzle) -> Answer:
    """Coordinates of the query light."""
    return format_point(place(grid_layout(puzzle.wiring), puzzle.placement))


def eccentricity(puzzle: Puzzle, light: Light) -> int:
    """Largest distance from `light` to any other light."""
    return max(distances_from(puzzle.wiring, light).values())


def brute1(puzzle: Puzzle) -> Answer:
    """Graph centre by definition: the light with the smallest eccentricity."""
    return min(puzzle.wiring, key=lambda light: eccentricity(puzzle, light))


def shifted_queries(puzzle: Puzzle, origin: Light) -> set[Point]:
    """Query points of the layouts at `origin` that only need a shift to match."""
    identity = Orientation(swap=False, sign_x=1, sign_y=1)
    query_points: set[Point] = set()
    for neighbour in neighbour_corners(puzzle.wiring, origin):
        layout = layout_from(puzzle.wiring, origin, neighbour)
        query_points.update(shifted_query(layout, puzzle.placement, identity))
    return query_points


def brute2(puzzle: Puzzle) -> Answer:
    """Try all eight corner pairs as layouts, only translating each."""
    query_points: set[Point] = set()
    for origin in find_corners(puzzle.wiring):
        query_points.update(shifted_queries(puzzle, origin))
    if len(query_points) != 1:
        raise ValueError(f"matching layouts give {query_points}, expected one point")
    return format_point(query_points.pop())


def gen(rng: random.Random) -> str:
    """A random puzzle input for differential testing."""
    return random_manual(rng)
