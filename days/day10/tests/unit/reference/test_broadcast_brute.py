"""Tests for the broadcast brute-force reference and its random maze regions."""

import random

import pytest

from days.day10.solution.broadcast.maze import mazes_of
from days.day10.solution.matching import region_cost
from days.day10.solution.reference.broadcast_brute import (
    NoBroadcastPlacementError,
    broadcast_brute_count,
    random_maze_region_text,
)
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit

OPPOSED_TEXT = "#######\n#@S#S@#\n#######"
STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
SEEDS = range(10)


def test_broadcast_brute_counts_broadcasts() -> None:
    """One broadcast moves both robots."""
    assert broadcast_brute_count(parse_region("#######\n#@S#@S#\n#######")) == 1


def test_broadcast_brute() -> None:
    """BFS over robot cells."""
    assert broadcast_brute_count(parse_region(STAGGER_TEXT)) == 3


def test_broadcast_brute_rejects_impossible() -> None:
    """Opposed corridors are never sheltered together."""
    with pytest.raises(NoBroadcastPlacementError, match="never"):
        broadcast_brute_count(parse_region(OPPOSED_TEXT))


@pytest.mark.parametrize("seed", SEEDS)
def test_random_maze_region_shape(seed: int) -> None:
    """One to three mazes side by side."""
    text = random_maze_region_text(random.Random(seed))
    rows = text.split("\n")
    count = (len(rows[0]) - 1) // 4
    assert len(rows) == 5
    assert {len(row) for row in rows} == {1 + 4 * count}
    assert count in {1, 2, 3}
    assert (text.count("@"), text.count("S")) == (count, count)
    assert len(mazes_of(parse_region(text))) == count


def test_random_maze_regions_pair_robots() -> None:
    """Every maze region has one reachable shelter per robot."""
    rng = random.Random(2)
    for _ in range(10):
        region = parse_region(random_maze_region_text(rng))
        assert len(region.robots) == len(region.shelters)
        assert region_cost(region) > 0
