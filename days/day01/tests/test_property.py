"""Property tests for day 01."""

import itertools
import math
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


@st.composite
def distinct_counts(draw: st.DrawFn) -> solve.Puzzle:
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
def test_agrees_with_brute_force(ids: solve.Puzzle) -> None:
    """Both parts match a direct sort by count."""
    ranking = sorted(set(ids), key=ids.count, reverse=True)
    assert solve.part1(ids) == math.prod(ranking[:PICK_COUNT])
    assert solve.part2(ids) == math.prod(ranking[-PICK_COUNT:])


@settings(max_examples=EXAMPLES)
@given(distinct_counts(), st.randoms())
def test_order_independent(ids: solve.Puzzle, rng: Random) -> None:
    """Reversing or shuffling the IDs changes nothing."""
    backwards = tuple(reversed(ids))
    shuffled = tuple(rng.sample(ids, len(ids)))
    for reordered in (backwards, shuffled):
        assert solve.part1(reordered) == solve.part1(ids)
        assert solve.part2(reordered) == solve.part2(ids)


@settings(max_examples=EXAMPLES)
@given(
    st.lists(
        st.integers(-ID_BOUND, ID_BOUND),
        min_size=1,
        max_size=MAX_LINES,
    ),
)
def test_parse_round_trip(ids: list[int]) -> None:
    """Formatting then parsing gives the IDs back."""
    text = "\n".join(map(str, ids))
    assert solve.parse(f"{text}\n") == tuple(ids)


@settings(max_examples=EXAMPLES)
@given(distinct_counts())
def test_ranking_invariants(ids: solve.Puzzle) -> None:
    """The ranking permutes the distinct IDs by non-increasing count."""
    counts = solve.count_ids(ids)
    ranking = solve.ranked_ids(counts, PICK_COUNT)
    assert sorted(ranking) == sorted(set(ids))
    ranked_counts = [counts[id_value] for id_value in ranking]
    assert ranked_counts == sorted(ranked_counts, reverse=True)
    assert sum(counts.values()) == len(ids)
