"""Unit tests of fitting a layout onto the anchors."""

import pytest

from days.day06.solution.panel.orientation import Move, Orientation, cell_of, move_onto, place, shifted_query
from days.day06.solution.panel.placement import Placement
from days.day06.tests.grids import IDENTITY, SQUARE_CELLS, UNKNOWN

pytestmark = pytest.mark.unit

SHIFTED_ANCHORS = (
    (1, (10, 20)),
    (3, (10, 22)),
    (7, (12, 20)),
)
SWAPPED_ANCHORS = (
    (1, (0, 0)),
    (3, (2, 0)),
    (7, (0, 2)),
)
COLLINEAR_ANCHORS = (
    (1, (0, 0)),
    (2, (0, 1)),
    (3, (0, 2)),
)
SHIFTED = Placement(anchors=SHIFTED_ANCHORS, query=9)
SWAP = Orientation(swap=True, sign_x=1, sign_y=1)


def test_cell_of_known_and_unknown_light() -> None:
    """Unknown lights are rejected."""
    assert cell_of(SQUARE_CELLS, 5) == (1, 1)
    with pytest.raises(ValueError, match="light 42 not in the grid"):
        cell_of(SQUARE_CELLS, UNKNOWN)


def test_move_onto_computes_shift() -> None:
    """The anchor fixes the translation."""
    move = move_onto(SQUARE_CELLS, SHIFTED_ANCHORS[0], IDENTITY)
    assert move == Move(orientation=IDENTITY, shift=(10, 20))


def test_shifted_query_fits_or_not() -> None:
    """Only a matching orientation yields a point."""
    assert shifted_query(SQUARE_CELLS, SHIFTED, IDENTITY) == ((12, 22),)
    assert shifted_query(SQUARE_CELLS, SHIFTED, SWAP) == ()


def test_place_finds_swapped_fit() -> None:
    """The swap orientation is found."""
    placement = Placement(anchors=SWAPPED_ANCHORS, query=9)
    assert place(SQUARE_CELLS, placement) == (2, 2)


def test_place_rejects_collinear_anchors() -> None:
    """Collinear anchors leave two fits."""
    placement = Placement(anchors=COLLINEAR_ANCHORS, query=9)
    with pytest.raises(ValueError, match="2 orientations fit"):
        place(SQUARE_CELLS, placement)
