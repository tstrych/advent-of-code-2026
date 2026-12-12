"""Component tests of the orientation and generator modules."""

import random
from math import isqrt

import pytest

from days.day06.solution import solve
from days.day06.solution.constants import GRID_SIDES
from days.day06.solution.panel.distances import find_corners
from days.day06.solution.panel.generator import random_manual
from days.day06.solution.panel.orientation import Move, Orientation, grid_layout, orientations, place
from days.day06.solution.panel.placement import Manual, Placement, format_point, parse_placement
from days.day06.solution.panel.wiring import parse_wiring
from days.day06.tests.grids import CENTRE, REAL_QUERY, SQUARE_CELLS, SQUARE_WIRING
from lib.parsing import blocks

pytestmark = pytest.mark.component

SHIFT = (5, -7)
ANCHOR_LIGHTS = (1, 3, 7)
SEEDS = range(5)


@pytest.mark.parametrize("turn", orientations())
def test_layout_then_place_for_every_orientation(turn: Orientation) -> None:
    """Placing recovers the centre under every symmetry."""
    move = Move(orientation=turn, shift=SHIFT)
    anchors = tuple((light, move.apply(SQUARE_CELLS[light])) for light in ANCHOR_LIGHTS)
    placement = Placement(anchors=anchors, query=CENTRE)
    assert place(grid_layout(SQUARE_WIRING), placement) == move.apply((1, 1))


@pytest.mark.parametrize("seed", SEEDS)
def test_random_manual_is_solvable(seed: int) -> None:
    """Generated manuals parse and place."""
    wiring_block, marks_block = blocks(random_manual(random.Random(seed)))
    wiring = parse_wiring(wiring_block)
    side = isqrt(len(wiring))
    assert side in GRID_SIDES
    assert (len(wiring), len(find_corners(wiring))) == (side * side, 4)
    placement = parse_placement(marks_block)
    assert [light for light, _ in placement.anchors] == [1, 2, 3]
    assert placement.query == REAL_QUERY
    expected = solve.brute2(Manual(wiring=wiring, placement=placement))
    assert format_point(place(grid_layout(wiring), placement)) == expected
