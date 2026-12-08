"""Day 07 entry point: locate the target from the instructions."""

import random

from days.day07.solution.constants import BARREL_TARGET, TARGET
from days.day07.solution.locations.dense import locate_by_least_squares
from days.day07.solution.locations.instructions import (
    Instruction,
    format_position,
    parse_instructions,
)
from days.day07.solution.locations.locating import locate_all
from days.day07.solution.locations.reference import generate_text, locate_target
from days.day07.solution.locations.system import determined_position
from lib.answer import Answer

type Puzzle = tuple[Instruction, ...]


def parse(text: str) -> Puzzle:
    """Turn the raw puzzle input into instructions."""
    return parse_instructions(text)


def part1(puzzle: Puzzle) -> Answer:
    """Position of the target as `x,y`."""
    known = locate_all(puzzle)
    if TARGET not in known:
        raise LookupError(f"{TARGET} cannot be located from {len(puzzle)} instructions")
    return format_position(known[TARGET])


def brute1(puzzle: Puzzle) -> Answer:
    """Part 1 by depth-first recursion."""
    return format_position(locate_target(puzzle, TARGET))


def gen(rng: random.Random) -> str:
    """Random small input for the diff test."""
    return generate_text(rng)


def part2(puzzle: Puzzle) -> Answer:
    """Position of the barrel as `x,y`."""
    return format_position(determined_position(puzzle, BARREL_TARGET))


def brute2(puzzle: Puzzle) -> Answer:
    """Part 2 by dense least squares."""
    return format_position(locate_by_least_squares(puzzle, BARREL_TARGET))
