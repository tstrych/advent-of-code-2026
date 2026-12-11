"""Unit tests of region parsing and distances."""

import pytest

from days.day10.solution.region import Region, distances_from, parse_region

pytestmark = pytest.mark.unit

CORRIDOR_TEXT = "####\n#@S#\n####"
SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"
ROBOT_CELL = (1, 1)
SHELTER_CELL = (1, 2)
CORRIDOR_CELLS = (ROBOT_CELL, SHELTER_CELL)
CORRIDOR = frozenset(CORRIDOR_CELLS)
CORRIDOR_REGION = Region(CORRIDOR, (ROBOT_CELL,), (SHELTER_CELL,))
CORRIDOR_DISTANCES = ((ROBOT_CELL, 0), (SHELTER_CELL, 1))
LEFT_SIDE_DISTANCES = ((ROBOT_CELL, 0), ((2, 1), 1))
SORTED_ROBOTS = ((0, 1), (0, 3))
SORTED_SHELTERS = ((0, 0), (0, 4))


def test_corridor_region() -> None:
    """Walkable cells, robot and shelter are read."""
    assert parse_region(CORRIDOR_TEXT) == CORRIDOR_REGION


def test_marks_are_sorted() -> None:
    """Robots and shelters come in cell order."""
    region = parse_region("S@.@S")
    assert region.robots == SORTED_ROBOTS
    assert region.shelters == SORTED_SHELTERS
    assert len(region.walkable) == 5


def test_distances_in_corridor() -> None:
    """Neighbouring cells are one move apart."""
    assert distances_from(CORRIDOR, ROBOT_CELL) == dict(CORRIDOR_DISTANCES)


def test_distances_stay_in_component() -> None:
    """Cells behind crystals are absent."""
    walkable = parse_region(SPLIT_TEXT).walkable
    assert distances_from(walkable, ROBOT_CELL) == dict(LEFT_SIDE_DISTANCES)
