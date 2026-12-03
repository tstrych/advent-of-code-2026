"""Day 01 — see PLAN.md."""

import math
from collections import Counter
from collections.abc import Sequence
from operator import itemgetter

from lib.aoc import ints

type Puzzle = tuple[int, ...]
type Answer = int | str | None
type Tally = tuple[int, int]
NOT_IMPLEMENTED: Answer = None
TOP_COUNT = 3


def parse(text: str) -> Puzzle:
    """Read one integer ID per line."""
    return tuple(ints(text))


def pick_ranked(ranked: Sequence[Tally], how_many: int, label: str) -> tuple[int, ...]:
    """Take the first IDs of a best-first ranking, rejecting too few or an ambiguous cut-off."""
    if len(ranked) < how_many:
        raise ValueError(f"found {len(ranked)} distinct IDs, expected at least {how_many}")
    if len(ranked) > how_many:
        last_in, first_out = ranked[how_many - 1], ranked[how_many]
        if last_in[1] == first_out[1]:
            raise ValueError(
                f"ambiguous {label}-{how_many}: tie between {last_in[0]} and {first_out[0]} "
                f"at count {last_in[1]}, expected distinct counts"
            )
    return tuple(identifier for identifier, _ in ranked[:how_many])


def most_common_ids(ids: Puzzle, how_many: int) -> tuple[int, ...]:
    """Return the most frequent IDs."""
    return pick_ranked(Counter(ids).most_common(), how_many, "top")


def least_common_ids(ids: Puzzle, how_many: int) -> tuple[int, ...]:
    """Return the least frequent IDs among those present."""
    ranked = sorted(Counter(ids).items(), key=itemgetter(1))
    return pick_ranked(ranked, how_many, "bottom")


def part1(puzzle: Puzzle) -> Answer:
    """Multiply the most frequent IDs together."""
    return math.prod(most_common_ids(puzzle, TOP_COUNT))


def part2(puzzle: Puzzle) -> Answer:
    """Multiply the least frequent IDs together."""
    return math.prod(least_common_ids(puzzle, TOP_COUNT))
