"""Unit tests of the brute-force references and random regions."""

import random

import pytest

from days.day10.solution.broadcast.maze import mazes_of
from days.day10.solution.reference.broadcast_brute import (
    NoBroadcastPlacementError,
    broadcast_brute_count,
    random_maze_region_text,
)
from days.day10.solution.reference.brute import NoPlacementError, placement_cost, random_region_text
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit

SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"
SHARED_TEXT = "######\n#@@SS#\n######"
OPPOSED_TEXT = "#######\n#@S#S@#\n#######"
NO_MATCHING_TEXT = "######\n#@#@S#\n#.#.S#\n######"
STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
SEEDS = range(10)


@pytest.mark.parametrize(("text", "cost"), [(SHARED_TEXT, 4), (SPLIT_TEXT, 2)])
def test_placement_cost(text: str, cost: int) -> None:
    """BFS over placements."""
    assert placement_cost(parse_region(text)) == cost


def test_placement_never_reached() -> None:
    """An impossible placement raises."""
    with pytest.raises(NoPlacementError, match="never reached"):
        placement_cost(parse_region(NO_MATCHING_TEXT))


def test_broadcast_brute() -> None:
    """BFS over robot cells."""
    assert broadcast_brute_count(parse_region(STAGGER_TEXT)) == 3


def test_broadcast_brute_never_reached() -> None:
    """Opposed robots cannot be sheltered."""
    with pytest.raises(NoBroadcastPlacementError):
        broadcast_brute_count(parse_region(OPPOSED_TEXT))


@pytest.mark.parametrize("seed", SEEDS)
def test_random_region_shape(seed: int) -> None:
    """A bordered 5x6 grid with equal robots and shelters."""
    text = random_region_text(random.Random(seed))
    rows = text.split("\n")
    assert len(rows) == 5
    assert {len(row) for row in rows} == {6}
    sides = "".join(row[0] + row[-1] for row in rows)
    assert set(rows[0] + rows[-1] + sides) == {"#"}
    robots = text.count("@")
    assert robots in {2, 3}
    assert text.count("S") == robots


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
