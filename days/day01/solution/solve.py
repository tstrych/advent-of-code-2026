"""Day 01 entry point — see output/PLAN.md.

Part 1 multiplies together the IDs that occur most often, part 2 those that
occur least often. parse only reads the IDs; each part ranks them by frequency.
"""

import math
from collections import Counter
from collections.abc import Iterable

from days.day01.solution.constants import PICK_COUNT
from lib.answer import Answer
from lib.parsing import lines

type Puzzle = tuple[int, ...]
type Ranking = tuple[int, ...]


def rank_by_frequency(ids: Iterable[int]) -> Ranking:
    """The distinct IDs, most frequent first (ties keep their first-seen order)."""
    return tuple(id_value for id_value, _ in Counter(ids).most_common())


def parse(text: str) -> Puzzle:
    """Read one integer ID per line, in input order."""
    return tuple(int(line) for line in lines(text))


def ranking_to_pick(ids: Iterable[int], pick_count: int) -> Ranking:
    """The IDs ranked by frequency; ValueError when fewer than `pick_count` of them are distinct."""
    ranking = rank_by_frequency(ids)
    if len(ranking) < pick_count:
        raise ValueError(
            f"got {len(ranking)} distinct IDs, expected at least {pick_count}",
        )
    return ranking


def part1(puzzle: Puzzle) -> Answer:
    """Product of the most frequent IDs."""
    return math.prod(ranking_to_pick(puzzle, PICK_COUNT)[:PICK_COUNT])


def part2(puzzle: Puzzle) -> Answer:
    """Product of the least frequent IDs."""
    return math.prod(ranking_to_pick(puzzle, PICK_COUNT)[-PICK_COUNT:])
