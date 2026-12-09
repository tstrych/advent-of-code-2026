"""Day 08 entry point — see output/PLAN.md."""

import random

from days.day08.solution.constants import START_OFFSET
from days.day08.solution.extension import extend
from days.day08.solution.spec import PasswordSpec, parse_password_spec, random_text
from days.day08.solution.tracing import trace_by_search, trace_fast, trace_letter
from lib.answer import Answer

type Puzzle = PasswordSpec


def parse(text: str) -> Puzzle:
    """Turn the raw puzzle input into a PasswordSpec."""
    return parse_password_spec(text)


def part1(puzzle: Puzzle) -> Answer:
    """The password: size letters from the 1-based start."""
    first = puzzle.start - 1
    return extend(puzzle.seed, first + puzzle.size)[first : first + puzzle.size]


def part2(puzzle: Puzzle) -> Answer:
    """The password read at the start moved by the offset."""
    return "".join(trace_fast(puzzle.seed, position) for position in offset_positions(puzzle))


def brute2(puzzle: Puzzle) -> Answer:
    """Reference for part 2 using binary search for each block."""
    return "".join(trace_by_search(puzzle.seed, position) for position in offset_positions(puzzle))


def offset_positions(puzzle: Puzzle) -> range:
    """The 0-based positions of the password after the offset."""
    first = puzzle.start - 1 + START_OFFSET
    return range(first, first + puzzle.size)


def brute1(puzzle: Puzzle) -> Answer:
    """Reference password resolved letter by letter backwards."""
    positions = range(puzzle.start - 1, puzzle.start - 1 + puzzle.size)
    return "".join(trace_letter(puzzle.seed, position) for position in positions)


def gen(rng: random.Random) -> str:
    """A random small input text."""
    return random_text(rng)
