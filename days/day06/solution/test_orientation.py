"""Tests for laying out the grid and fitting it to the anchors."""

import pytest

from days.day06.solution.panel.orientation import Orientation, grid_layout, orientations, place
from days.day06.solution.panel.placement import Placement
from days.day06.solution.panel.wiring import parse_wiring

pytestmark = pytest.mark.unit

EXAMPLE = "7-8\n6-9,8\n1-4,6\n5-7,6,2\n9-2,4\n3-1\n8-3\n"
ANCHORS = (
    (1, (11, 20)),
    (2, (10, 22)),
    (3, (12, 20)),
)
CORNER_CELLS = (
    (2, (0, 0)),
    (4, (0, 2)),
    (9, (0, 1)),
    (7, (2, 0)),
    (3, (2, 2)),
)
STRIP = (
    (1, (0, 0)),
    (2, (0, 1)),
    (3, (0, 2)),
)
ABSENT_LIGHT = 99


def test_grid_layout() -> None:
    """Origin 2 and neighbour corner 4 span the first row."""
    layout = grid_layout(parse_wiring(EXAMPLE))
    for light, cell in CORNER_CELLS:
        assert layout[light] == cell


def test_orientation_apply() -> None:
    """Swapping happens before the signs."""
    turned = Orientation(swap=True, sign_x=-1, sign_y=1)
    assert turned.apply((1, 2)) == (-2, 1)


def test_orientations_are_distinct() -> None:
    """There are eight different dihedral orientations."""
    cell = (1, 2)
    images = {orientation.apply(cell) for orientation in orientations()}
    assert len(images) == 8


def test_place_example() -> None:
    """Light 7 lands on 12,22."""
    layout = grid_layout(parse_wiring(EXAMPLE))
    placement = Placement(anchors=ANCHORS, query=7)
    assert place(layout, placement) == (12, 22)


def test_collinear_anchors_raise() -> None:
    """Collinear anchors leave more than one orientation."""
    layout = {**dict(STRIP), 4: (1, 0)}
    placement = Placement(anchors=STRIP, query=4)
    with pytest.raises(ValueError, match="orientations"):
        place(layout, placement)


def test_missing_light_raises() -> None:
    """A query light outside the grid is named."""
    layout = grid_layout(parse_wiring(EXAMPLE))
    placement = Placement(anchors=ANCHORS, query=ABSENT_LIGHT)
    with pytest.raises(ValueError, match=str(ABSENT_LIGHT)):
        place(layout, placement)
