"""Tests for the min-cost robot-shelter matching."""

import pytest

from days.day10.solution.matching import NoMatchingError, region_cost
from days.day10.solution.region import parse_region

pytestmark = pytest.mark.unit

SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"
SHARED_TEXT = "######\n#@@SS#\n######"
UNEVEN_TEXT = "####\n#@.#\n####"
NO_MATCHING_TEXT = "######\n#@#@S#\n#.#.S#\n######"


def test_region_cost_picks_the_cheapest_matching() -> None:
    """Each robot takes its adjacent shelter."""
    region = parse_region("#######\n#S@.@S#\n#######")
    assert region_cost(region) == 2


def test_shared_component_cost() -> None:
    """The cheapest matching is summed."""
    assert region_cost(parse_region(SHARED_TEXT)) == 4


def test_region_cost_matches_within_components() -> None:
    """Unreachable pairs are only forbidden, not an error."""
    region = parse_region("#######\n#@S#S@#\n#######")
    assert region_cost(region) == 2


def test_unreachable_pairs_are_forbidden() -> None:
    """Each robot takes the shelter on its side."""
    assert region_cost(parse_region(SPLIT_TEXT)) == 2


def test_region_cost_rejects_no_matching() -> None:
    """Both shelters lie behind the crystal column from one robot."""
    region = parse_region("######\n#@#SS#\n###@.#\n######")
    with pytest.raises(NoMatchingError, match="robots"):
        region_cost(region)


def test_infeasible_matching() -> None:
    """Shelters out of reach give a chained error."""
    with pytest.raises(NoMatchingError, match="no matching of robots") as caught:
        region_cost(parse_region(NO_MATCHING_TEXT))
    assert isinstance(caught.value.__cause__, ValueError)


def test_region_cost_rejects_unequal_counts() -> None:
    """Two robots with one shelter is an error."""
    region = parse_region("#####\n#@@S#\n#####")
    with pytest.raises(NoMatchingError, match="2 robots"):
        region_cost(region)


def test_uneven_counts() -> None:
    """A robot without a shelter is refused."""
    with pytest.raises(NoMatchingError, match="1 robots and 0 shelters"):
        region_cost(parse_region(UNEVEN_TEXT))
