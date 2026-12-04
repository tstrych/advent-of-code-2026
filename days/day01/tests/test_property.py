"""Property tests for day 01."""

import itertools
import math
from collections.abc import Iterable
from random import Random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day01.solution import solve
from days.day01.solution.constants import PICK_COUNT

pytestmark = pytest.mark.property

EXAMPLES = 50
MAX_ID = 999
MAX_DISTINCT = 8
ID_BOUND = 1000000
MAX_LINES = 30


def as_text(ids: Iterable[int]) -> str:
    """The IDs as the puzzle writes them: one per line."""
    return "".join(f"{id_value}\n" for id_value in ids)


@st.composite
def distinct_counts(draw: st.DrawFn) -> tuple[int, ...]:
    """Shuffled IDs where every distinct ID has a different count."""
    id_values = st.integers(1, MAX_ID)
    ids = draw(
        st.lists(id_values, min_size=3, max_size=MAX_DISTINCT, unique=True),
    )
    counts = draw(st.permutations(range(1, len(ids) + 1)))
    repeated: list[int] = []
    for id_value, count in zip(ids, counts, strict=True):
        repeated.extend(itertools.repeat(id_value, count))
    return tuple(draw(st.permutations(repeated)))


@settings(max_examples=EXAMPLES)
@given(distinct_counts())
def test_agrees_with_brute_force(ids: tuple[int, ...]) -> None:
    """Both parts match a direct sort by count."""
    ranking = sorted(set(ids), key=ids.count, reverse=True)
    puzzle = solve.parse(as_text(ids))
    assert solve.part1(puzzle) == math.prod(ranking[:PICK_COUNT])
    assert solve.part2(puzzle) == math.prod(ranking[-PICK_COUNT:])


@settings(max_examples=EXAMPLES)
@given(distinct_counts(), st.randoms())
def test_order_independent(ids: tuple[int, ...], rng: Random) -> None:
    """Reversing or shuffling the IDs changes nothing."""
    puzzle = solve.parse(as_text(ids))
    backwards = tuple(reversed(ids))
    shuffled = tuple(rng.sample(ids, len(ids)))
    for reordered in (backwards, shuffled):
        assert solve.part1(solve.parse(as_text(reordered))) == solve.part1(puzzle)
        assert solve.part2(solve.parse(as_text(reordered))) == solve.part2(puzzle)


@settings(max_examples=EXAMPLES)
@given(
    st.lists(
        st.integers(-ID_BOUND, ID_BOUND),
        min_size=1,
        max_size=MAX_LINES,
    ),
)
def test_parse_round_trip(ids: list[int]) -> None:
    """Formatting then parsing gives the IDs' ranking back."""
    assert solve.parse(as_text(ids)) == solve.rank_by_frequency(ids)


@settings(max_examples=EXAMPLES)
@given(distinct_counts())
def test_ranking_invariants(ids: tuple[int, ...]) -> None:
    """The ranking permutes the distinct IDs by non-increasing count."""
    ranking = solve.rank_by_frequency(ids)
    assert sorted(ranking) == sorted(set(ids))
    ranked_counts = [ids.count(id_value) for id_value in ranking]
    assert ranked_counts == sorted(ranked_counts, reverse=True)
