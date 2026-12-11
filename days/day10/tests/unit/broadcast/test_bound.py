"""Unit tests of group bounds and the estimate."""

import pytest

from days.conftest import DayFiles
from days.day10.solution.broadcast.bound import Estimate, estimate_for, group_bound
from days.day10.solution.broadcast.maze import mazes_of
from days.day10.solution.region import parse_region
from lib.parsing import blocks

pytestmark = pytest.mark.unit

CORRIDOR_TEXT = "####\n#@S#\n####"
OPPOSED_TEXT = "#######\n#@S#S@#\n#######"
STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
START_FORMATION = (0,)
SHELTER_FORMATION = (1,)
LONE_GROUPS = (START_FORMATION,)
PAIR_GROUPS = ((0, 1),)
THREE_GROUPS = ((0, 1), (0, 2), (1, 2))
SHAPE_CASES = ((CORRIDOR_TEXT, LONE_GROUPS), (STAGGER_TEXT, PAIR_GROUPS))


def test_corridor_bound() -> None:
    """One broadcast from the start, none at the shelter."""
    assert group_bound(mazes_of(parse_region(CORRIDOR_TEXT))) == {SHELTER_FORMATION: 0, START_FORMATION: 1}


def test_opposed_bound_has_only_shelter_formation() -> None:
    """Nothing else leads to the shelters."""
    assert group_bound(mazes_of(parse_region(OPPOSED_TEXT))) == {(1, 0): 0}


def test_stagger_bound() -> None:
    """The start needs three broadcasts."""
    bound = group_bound(mazes_of(parse_region(STAGGER_TEXT)))
    assert bound[0, 0] == 3
    assert bound[2, 1] == 0


def test_estimate_covers_known_formations() -> None:
    """Only formations in every bound are covered."""
    estimate = Estimate(LONE_GROUPS, ({SHELTER_FORMATION: 0, START_FORMATION: 1},))
    assert estimate.covers(START_FORMATION)
    assert not estimate.covers((2,))
    assert estimate.of(START_FORMATION) == 1


def test_estimate_covers_and_measures() -> None:
    """A single maze forms its own group."""
    estimate = estimate_for(mazes_of(parse_region(CORRIDOR_TEXT)))
    assert estimate.groups == LONE_GROUPS
    assert estimate.covers(START_FORMATION)
    assert estimate.of(START_FORMATION) == 1


@pytest.mark.parametrize(("text", "groups"), SHAPE_CASES)
def test_group_shapes(text: str, groups: tuple[tuple[int, ...], ...]) -> None:
    """A lone maze is its own group, otherwise pairs."""
    assert estimate_for(mazes_of(parse_region(text))).groups == groups


def test_group_shapes_of_three_mazes(day_files: DayFiles) -> None:
    """Three mazes give three pairs."""
    first = blocks(day_files.text("example1.txt"))[0]
    mazes = mazes_of(parse_region(first))
    assert estimate_for(mazes).groups == THREE_GROUPS
