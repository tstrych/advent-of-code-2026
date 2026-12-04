"""deal contracts on lib/ helpers: they are attached, hold on generated inputs and fire when broken."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import deal
import pytest
from hypothesis import given
from hypothesis import strategies as st

from lib import search, sequences

pytestmark = pytest.mark.contract

CONTRACTED = (search.bfs, search.dijkstra, sequences.find_cycle, sequences.merge_intervals)
GENERATED_CASES = 200
BOUND = 50
MAX_SPANS = 20
MODULI = st.integers(min_value=1, max_value=BOUND)
SPAN = st.tuples(st.integers(-BOUND, BOUND), st.integers(0, BOUND))
SPANS = st.lists(SPAN, max_size=MAX_SPANS)
DISJOINT = ((1, 3), (5, 6))
TOUCHING = ((1, 3), (4, 6))
UNSORTED = ((5, 6), (1, 3))


@dataclass(frozen=True)
class Counter:
    """Counting modulo `modulus`: a pure cycle of that length starting at 0."""

    modulus: int

    def following(self, count: int) -> int:
        """The next count."""
        return (count + 1) % self.modulus


def contract_count(function: Callable[..., object]) -> int:
    """How many deal contracts decorate the function."""
    return sum(1 for _ in deal.introspection.get_contracts(function))


def path_neighbours(node: int) -> list[int]:
    """0 -> 1 and nothing else."""
    return [] if node else [1]


def downhill_edges(node: str) -> list[tuple[str, int]]:
    """A single edge from `start` with cost -1."""
    return [("away", -1)] if node == "start" else []


@pytest.mark.parametrize("function", CONTRACTED, ids=lambda function: function.__name__)
def test_contracts_are_attached(function: Callable[..., object]) -> None:
    """Each helper with a crisp invariant carries it as a deal contract."""
    assert contract_count(function)


def test_merge_intervals_cases() -> None:
    """deal.cases generates interval lists from the signature; every call keeps the postcondition."""
    for case in deal.cases(sequences.merge_intervals, count=GENERATED_CASES):
        case()


@given(SPANS)
def test_merged_output_is_disjoint(spans: list[tuple[int, int]]) -> None:
    """Merged output is sorted and neither overlapping nor touching."""
    merged = sequences.merge_intervals((low, low + width) for low, width in spans)
    assert sequences.are_sorted_and_disjoint(merged)


@pytest.mark.parametrize("intervals", [(), DISJOINT])
def test_disjoint_predicate_accepts(intervals: tuple[tuple[int, int], ...]) -> None:
    """No intervals, or sorted ones with a gap between them, meet the postcondition."""
    assert sequences.are_sorted_and_disjoint(list(intervals))


@pytest.mark.parametrize("intervals", [TOUCHING, UNSORTED])
def test_disjoint_predicate_refuses(intervals: tuple[tuple[int, int], ...]) -> None:
    """Touching (3, 4) and unsorted lists break the merge_intervals postcondition."""
    assert not sequences.are_sorted_and_disjoint(list(intervals))


@given(MODULI, st.integers(0, BOUND))
def test_find_cycle_span(modulus: int, offset: int) -> None:
    """Counting modulo m from any start: the cycle starts at 0 and is m long, within the postcondition."""
    counter = Counter(modulus)
    assert sequences.find_cycle(offset % modulus, counter.following) == (0, modulus)


def test_dijkstra_rejects_negative_costs() -> None:
    """A negative edge drives a distance below zero, which the postcondition refuses."""
    with pytest.raises(deal.PostContractError):
        search.dijkstra("start", downhill_edges)


def test_bfs_start_is_at_zero() -> None:
    """BFS on a two-node graph: the start is at 0, its neighbour at 1, inside the postcondition."""
    assert search.bfs(0, path_neighbours) == {0: 0, 1: 1}
