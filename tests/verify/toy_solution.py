"""A toy solution module the in-process runner tests import in place of a day's solution/solve.py.

Part 1 sums the integers (times `scale`), brute1 sums them one by one, part 2 is not done yet, gen makes small
random inputs and explore summarises a text: the whole solution contract, small enough to reason about.
"""

from __future__ import annotations

import random

from lib.parsing import ints

type Puzzle = list[int]

MAX_NUMBERS = 5
MAX_VALUE = 9


def parse(text: str) -> Puzzle:
    """All integers of the input."""
    return ints(text)


def part1(puzzle: Puzzle, scale: int = 1) -> int:
    """Their sum, times `scale`."""
    return sum(puzzle) * scale


def part2(puzzle: Puzzle) -> int:
    """Not implemented yet, as a freshly scaffolded part."""
    raise NotImplementedError(f"part 2 of the toy ({len(puzzle)} numbers)")


def brute1(puzzle: Puzzle, scale: int = 1) -> int:
    """The same sum, one number at a time."""
    return sum(number * scale for number in puzzle)


def gen(rng: random.Random) -> str:
    """A few small numbers on one line."""
    count = rng.randint(1, MAX_NUMBERS)
    numbers = [str(rng.randint(0, MAX_VALUE)) for _ in range(count)]
    line = " ".join(numbers)
    return f"{line}\n"


def explore(text: str) -> dict[str, int]:
    """Line and integer counts of the text."""
    return {"lines": len(text.splitlines()), "ints": len(ints(text))}
