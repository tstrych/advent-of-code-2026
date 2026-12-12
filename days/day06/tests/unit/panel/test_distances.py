"""Tests for the wire-distance helpers."""

import pytest

from days.day06.solution.panel.distances import centre_light, distances_from, find_corners
from days.day06.solution.panel.wiring import parse_wiring

pytestmark = pytest.mark.unit

EXAMPLE = "7-8\n6-9,8\n1-4,6\n5-7,6,2\n9-2,4\n3-1\n8-3\n"


def test_distances_from_corner() -> None:
    """BFS distances from corner 4 in the example."""
    distances = distances_from(parse_wiring(EXAMPLE), 4)
    assert distances[4] == 0
    assert distances[6] == 2
    assert distances[7] == 4


def test_find_corners() -> None:
    """The example's four corners."""
    assert find_corners(parse_wiring(EXAMPLE)) == (2, 3, 4, 7)


def test_centre_light() -> None:
    """The example's centre is 6."""
    assert centre_light(parse_wiring(EXAMPLE)) == 6


def test_wrong_corner_count_raises() -> None:
    """A graph without four corners is rejected."""
    with pytest.raises(ValueError, match="corners"):
        find_corners(parse_wiring("1-2\n"))
