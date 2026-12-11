"""Tests for the region parser and its distances."""

import pytest

from days.day10.solution.region import distances_from, parse_region

pytestmark = pytest.mark.unit


def test_parse_region_locates_cells() -> None:
    """Crystals are excluded; robots and shelters are located."""
    region = parse_region("####\n#@S#\n#.##\n####")
    assert region.walkable == frozenset(((1, 1), (1, 2), (2, 1)))
    assert region.robots == ((1, 1),)
    assert region.shelters == ((1, 2),)


def test_distances_from_goes_around_crystals() -> None:
    """The distance follows walkable cells."""
    region = parse_region("#####\n#@#S#\n#...#\n#####")
    assert distances_from(region.walkable, (1, 1))[1, 3] == 4


def test_distances_from_omits_other_components() -> None:
    """Cells behind a crystal column are not keys."""
    region = parse_region("#####\n#@#S#\n#####")
    assert distances_from(region.walkable, (1, 1)) == {(1, 1): 0}
