"""Day 03 entry point — see output/PLAN.md."""

import random

from days.day03.solution.rotated import (
    count_by_corner_and_side,
    count_rotated_squares,
    random_map,
)
from days.day03.solution.squares import Trees, count_squares, tree_positions
from lib.answer import Answer

type Puzzle = Trees


def parse(text: str) -> Puzzle:
    """Turn the raw puzzle input into the set of tree positions."""
    return tree_positions(text)


def part1(puzzle: Puzzle) -> Answer:
    """Count the axis-aligned squares cornered by four trees."""
    return count_squares(puzzle)


def part2(puzzle: Puzzle) -> Answer:
    """Count the squares of any rotation cornered by four trees."""
    return count_rotated_squares(puzzle)


def brute2(puzzle: Puzzle) -> Answer:
    """Reference answer for part 2 on small maps."""
    return count_by_corner_and_side(puzzle)


def gen(rng: random.Random) -> str:
    """Random small input for `--diff`."""
    return random_map(rng)
