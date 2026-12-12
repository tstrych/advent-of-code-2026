"""Tests for the placement brute-force reference and its random regions."""

import random

import pytest

from days.day10.solution.matching import region_cost
from days.day10.solution.reference.brute import NoPlacementError, placement_cost, random_region_text
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit

SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"
SHARED_TEXT = "######\n#@@SS#\n######"
NO_MATCHING_TEXT = "######\n#@#@S#\n#.#.S#\n######"
SEEDS = range(10)


@pytest.mark.parametrize(("text", "cost"), [(SHARED_TEXT, 4), (SPLIT_TEXT, 2)])
def test_placement_cost(text: str, cost: int) -> None:
    """BFS over placements; a blocked robot costs no extra moves."""
    assert placement_cost(parse_region(text)) == cost


def test_placement_never_reached() -> None:
    """An impossible placement raises."""
    with pytest.raises(NoPlacementError, match="never reached"):
        placement_cost(parse_region(NO_MATCHING_TEXT))


def test_placement_cost_rejects_unreachable() -> None:
    """A walled-off shelter is never reached."""
    region = parse_region("#####\n#@#S#\n#####")
    with pytest.raises(NoPlacementError, match="never"):
        placement_cost(region)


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
