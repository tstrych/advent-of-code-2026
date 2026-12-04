"""Day 01 entry point — see output/PLAN.md.

Part 1 multiplies together the IDs that occur most often, part 2 those that
occur least often.
"""

import math
from collections import Counter

from days.day01.solution.constants import PICK_COUNT
from lib.parsing import lines

type Puzzle = tuple[int, ...]
type Answer = int | str


def parse(text: str) -> Puzzle:
    """Read one integer ID per line."""
    return tuple(int(line) for line in lines(text))


def count_ids(ids: Puzzle) -> Counter[int]:
    """Count how often each ID occurs."""
    return Counter(ids)


def ranked_ids(counts: Counter[int], pick_count: int) -> tuple[int, ...]:
    """Return all IDs, most frequent first, requiring at least `pick_count`."""
    if len(counts) < pick_count:
        raise ValueError(
            f"got {len(counts)} distinct IDs, expected at least {pick_count}",
        )
    return tuple(id_value for id_value, _ in counts.most_common())


def part1(puzzle: Puzzle) -> Answer:
    """Product of the most frequent IDs."""
    return math.prod(ranked_ids(count_ids(puzzle), PICK_COUNT)[:PICK_COUNT])


def part2(puzzle: Puzzle) -> Answer:
    """Product of the least frequent IDs."""
    return math.prod(ranked_ids(count_ids(puzzle), PICK_COUNT)[-PICK_COUNT:])
