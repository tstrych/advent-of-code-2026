"""Property tests on random regions."""

import random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day10.solution import solve
from days.day10.solution.broadcast.bound import estimate_for, group_bound
from days.day10.solution.broadcast.maze import mazes_of
from days.day10.solution.broadcast.search import fewest_broadcasts
from days.day10.solution.reference.brute import random_region_text
from days.day10.solution.region import parse_region
from days.day10.tests.region_checks import (
    assert_one_broadcast_closer,
    costs_by_matching,
    costs_by_placement,
    slowest_alone,
)
from lib.parsing import blocks

pytestmark = pytest.mark.property

FEW_EXAMPLES = 20
SOME_EXAMPLES = 30
MORE_EXAMPLES = 40
MOST_EXAMPLES = 50
SEED_BITS = 32

seeds = st.integers(0, 2**SEED_BITS - 1)


def _text(seed: int) -> str:
    return solve.gen(random.Random(seed))


def _puzzle(seed: int) -> solve.Puzzle:
    return solve.parse(_text(seed))


@settings(max_examples=SOME_EXAMPLES, deadline=None)
@given(seeds)
def test_part1_matches_brute(seed: int) -> None:
    """The matching equals the placement BFS."""
    puzzle = _puzzle(seed)
    assert solve.part1(puzzle) == solve.brute1(puzzle)


@settings(max_examples=SOME_EXAMPLES, deadline=None)
@given(seeds)
def test_part2_matches_brute(seed: int) -> None:
    """A* equals the BFS over robot cells."""
    puzzle = _puzzle(seed)
    assert solve.part2(puzzle) == solve.brute2(puzzle)


@settings(max_examples=MORE_EXAMPLES, deadline=None)
@given(seeds)
def test_matching_exists_iff_placement_reachable(seed: int) -> None:
    """Both fail together, or agree."""
    region = parse_region(random_region_text(random.Random(seed)))
    assert costs_by_matching(region) == costs_by_placement(region)


@settings(max_examples=SOME_EXAMPLES, deadline=None)
@given(seeds)
def test_broadcasts_not_below_slowest_robot(seed: int) -> None:
    """No region finishes before its slowest robot could."""
    for region in _puzzle(seed):
        assert fewest_broadcasts(region) >= slowest_alone(region)


@settings(max_examples=SOME_EXAMPLES, deadline=None)
@given(seeds)
def test_estimate_is_admissible(seed: int) -> None:
    """The estimate never exceeds the truth and is exact for two mazes."""
    for region in _puzzle(seed):
        mazes = mazes_of(region)
        estimated = estimate_for(mazes).of(tuple(maze.start for maze in mazes))
        count = fewest_broadcasts(region)
        assert estimated <= count
        assert len(mazes) > 2 or estimated == count


@settings(max_examples=SOME_EXAMPLES, deadline=None)
@given(seeds)
def test_bound_is_consistent(seed: int) -> None:
    """Every formation has a best broadcast one closer and none better."""
    for region in _puzzle(seed):
        group = mazes_of(region)[:2]
        bound = group_bound(group)
        shelter_formation = tuple(maze.shelter for maze in group)
        for formation in bound.keys() - {shelter_formation}:
            assert_one_broadcast_closer(group, bound, formation)


@settings(max_examples=FEW_EXAMPLES, deadline=None)
@given(seeds)
def test_region_order_is_irrelevant(seed: int) -> None:
    """Reordering regions keeps both answers."""
    text = _text(seed)
    puzzle = solve.parse(text)
    swapped = solve.parse("\n\n".join(reversed(blocks(text))))
    assert solve.part1(swapped) == solve.part1(puzzle)
    assert solve.part2(swapped) == solve.part2(puzzle)


@settings(max_examples=MOST_EXAMPLES, deadline=None)
@given(seeds)
def test_parse_counts(seed: int) -> None:
    """Every region, robot and shelter is kept."""
    text = _text(seed)
    puzzle = solve.parse(text)
    assert len(puzzle) == len(blocks(text))
    assert sum(len(region.robots) for region in puzzle) == text.count("@")
    assert sum(len(region.shelters) for region in puzzle) == text.count("S")
    assert all(region.walkable.issuperset(region.robots + region.shelters) for region in puzzle)
