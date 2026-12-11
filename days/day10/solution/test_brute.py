"""Tests for the brute-force reference."""

import random

import pytest

from days.day10.solution.matching import region_cost
from days.day10.solution.reference.broadcast_brute import (
    NoBroadcastPlacementError,
    broadcast_brute_count,
    random_maze_region_text,
)
from days.day10.solution.reference.brute import NoPlacementError, placement_cost, random_region_text
from days.day10.solution.reference.drafting import draft_text, random_paths
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit


def test_broadcast_brute_counts_broadcasts() -> None:
    """One broadcast moves both robots."""
    assert broadcast_brute_count(parse_region("#######\n#@S#@S#\n#######")) == 1


def test_broadcast_brute_rejects_impossible() -> None:
    """Opposed corridors are never sheltered together."""
    with pytest.raises(NoBroadcastPlacementError, match="never"):
        broadcast_brute_count(parse_region("#######\n#@S#S@#\n#######"))


def test_random_maze_regions_pair_robots() -> None:
    """Every maze region has one reachable shelter per robot."""
    rng = random.Random(2)
    for _ in range(10):
        region = parse_region(random_maze_region_text(rng))
        assert len(region.robots) == len(region.shelters)
        assert region_cost(region) > 0


def test_placement_cost_swaps_blocked_roles() -> None:
    """A blocked robot costs no extra moves."""
    region = parse_region("######\n#@@SS#\n######")
    assert placement_cost(region) == 4


def test_placement_cost_rejects_unreachable() -> None:
    """A walled-off shelter is never reached."""
    region = parse_region("#####\n#@#S#\n#####")
    with pytest.raises(NoPlacementError, match="never"):
        placement_cost(region)


def test_draft_text_fills_gaps_with_crystals() -> None:
    """Cells without a mark become crystals."""
    assert draft_text({(0, 1): "@", (1, 0): "S"}, 2, 3) == "#@#\nS##"


def test_random_paths_keeps_interior_order() -> None:
    """The paths are a repeatable ordered selection of the interior."""
    interior = [(row, col) for row in range(4) for col in range(5)]
    paths = random_paths(random.Random(3), interior)
    assert paths == sorted(set(paths) & set(interior))
    assert 0 < len(paths) < len(interior)
    assert paths == random_paths(random.Random(3), interior)


def test_random_region_text_agrees_with_matching() -> None:
    """Brute force and matching agree on every solvable random region."""
    rng = random.Random(1)
    solved = 0
    for _ in range(10):
        region = parse_region(random_region_text(rng))
        assert 2 <= len(region.robots) <= 3
        try:
            moves = placement_cost(region)
        except NoPlacementError:
            continue
        assert moves == region_cost(region)
        solved += 1
    assert solved
