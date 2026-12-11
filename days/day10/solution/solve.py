"""Day 10 entry point — see output/PLAN.md."""

import math
import random

from days.day10.solution.broadcast.search import fewest_broadcasts
from days.day10.solution.matching import region_cost
from days.day10.solution.reference.broadcast_brute import (
    NoBroadcastPlacementError,
    broadcast_brute_count,
    random_maze_region_text,
)
from days.day10.solution.reference.brute import placement_cost
from days.day10.solution.region import Region, parse_region
from lib.answer import Answer
from lib.parsing import blocks

type Puzzle = tuple[Region, ...]


def parse(text: str) -> Puzzle:
    """One region per blank-line-separated grid."""
    return tuple(parse_region(region_text) for region_text in blocks(text))


def part1(puzzle: Puzzle) -> Answer:
    """Product of the regions' costs."""
    return math.prod(region_cost(region) for region in puzzle)


def part2(puzzle: Puzzle) -> Answer:
    """Product of the regions' fewest broadcasts."""
    return math.prod(fewest_broadcasts(region) for region in puzzle)


def brute1(puzzle: Puzzle) -> Answer:
    """Part 1 by BFS over robot placements."""
    return math.prod(placement_cost(region) for region in puzzle)


def brute2(puzzle: Puzzle) -> Answer:
    """Part 2 by BFS over robot cells."""
    return math.prod(broadcast_brute_count(region) for region in puzzle)


def _solvable_region_text(rng: random.Random) -> str:
    while True:
        text = random_maze_region_text(rng)
        try:
            broadcast_brute_count(parse_region(text))
        except NoBroadcastPlacementError:
            continue
        return text


def gen(rng: random.Random) -> str:
    """One or two random small maze regions."""
    return "\n\n".join(_solvable_region_text(rng) for _ in range(rng.randint(1, 2)))
