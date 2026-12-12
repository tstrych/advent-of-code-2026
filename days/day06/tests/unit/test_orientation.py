"""Unit tests of the orientation and layout geometry."""

import pytest

from days.day06.solution.panel import orientation as geometry
from days.day06.tests.grids import IDENTITY, SQUARE_CELLS, SQUARE_WIRING

pytestmark = pytest.mark.unit

CELL = (2, 3)
FLIPPED = geometry.Orientation(swap=False, sign_x=1, sign_y=-1)
TURNED = geometry.Orientation(swap=True, sign_x=-1, sign_y=1)
BETWEEN = (
    (2, 0, (0, 2)),
    (2, 4, (2, 0)),
    (4, 2, (2, 2)),
    (0, 2, (0, 0)),
)


def test_orientation_apply() -> None:
    """Swap and signs act on the cell."""
    assert IDENTITY.apply(CELL) == CELL
    assert TURNED.apply(CELL) == (-3, 2)
    assert FLIPPED.apply(CELL) == (2, -3)


def test_move_apply_adds_shift() -> None:
    """A move orients and then shifts."""
    move = geometry.Move(orientation=FLIPPED, shift=(10, 22))
    assert move.apply((1, 2)) == (11, 20)


def test_orientations_are_eight_distinct() -> None:
    """There are eight different symmetries."""
    every = geometry.orientations()
    assert len(every) == 8
    assert len(set(every)) == 8
    assert len({turn.apply((1, 2)) for turn in every}) == 8


@pytest.mark.parametrize(("near", "far", "cell"), BETWEEN)
def test_cell_between_two_corners(near: int, far: int, cell: geometry.Cell) -> None:
    """Two distances fix the cell."""
    assert geometry.cell_between(near, far, 2) == cell


def test_layout_from_first_row() -> None:
    """Corner 3 ends the first row."""
    assert geometry.layout_from(SQUARE_WIRING, 1, 3) == SQUARE_CELLS


def test_layout_from_first_column_transposes() -> None:
    """Choosing corner 7 transposes the grid."""
    transposed = {light: (col, row) for light, (row, col) in SQUARE_CELLS.items()}
    layout = geometry.layout_from(SQUARE_WIRING, 1, 7)
    assert layout == transposed
    assert layout[3] == (2, 0)


def test_neighbour_corners_are_one_side_away() -> None:
    """Both opposite corners share neighbours."""
    assert geometry.neighbour_corners(SQUARE_WIRING, 1) == (3, 7)
    assert geometry.neighbour_corners(SQUARE_WIRING, 9) == (3, 7)


def test_grid_layout_of_square() -> None:
    """The square lays out row by row."""
    assert geometry.grid_layout(SQUARE_WIRING) == SQUARE_CELLS
