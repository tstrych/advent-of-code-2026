"""Tests for the min-cost matching."""

import pytest

from days.day10.solution.matching import NoMatchingError, region_cost
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit


def test_region_cost_picks_the_cheapest_matching() -> None:
    """Each robot takes its adjacent shelter."""
    region = parse_region("#######\n#S@.@S#\n#######")
    assert region_cost(region) == 2


def test_region_cost_matches_within_components() -> None:
    """Unreachable pairs are only forbidden, not an error."""
    region = parse_region("#######\n#@S#S@#\n#######")
    assert region_cost(region) == 2


def test_region_cost_rejects_no_matching() -> None:
    """Both shelters lie behind the crystal column from one robot."""
    region = parse_region("######\n#@#SS#\n###@.#\n######")
    with pytest.raises(NoMatchingError, match="robots"):
        region_cost(region)


def test_region_cost_rejects_unequal_counts() -> None:
    """Two robots with one shelter is an error."""
    region = parse_region("#####\n#@@S#\n#####")
    with pytest.raises(NoMatchingError, match="2 robots"):
        region_cost(region)
