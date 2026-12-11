"""Tests for link propagation and the shapes it deduces."""

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.linking import deduced_shapes, propagate
from days.day09.solution.traces.shapes import Shape

pytestmark = pytest.mark.unit

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
STRIP_TEXT = "....\n...."

GIVEN_SQUARE_LINKS = 12
EDGE_LINKS = 8
CIRCUIT_LINKS = 4

STRIP_CORNERS = (
    ((0, 0), Shape.SOUTH_EAST),
    ((0, 3), Shape.SOUTH_WEST),
    ((1, 0), Shape.NORTH_EAST),
    ((1, 3), Shape.NORTH_WEST),
)


def test_propagate_decides_the_square() -> None:
    """The 2x2 board is fully decided."""
    links = propagate(parse_board(SQUARE_TEXT))
    assert len(links) == GIVEN_SQUARE_LINKS
    assert sum(links.values()) == CIRCUIT_LINKS


def test_propagate_deduces_a_circuit() -> None:
    """A 2x2 damaged board is forced."""
    board = parse_board(SQUARE_TEXT)
    shapes = deduced_shapes(board, propagate(board))
    assert shapes == {
        (0, 0): Shape.SOUTH_EAST,
        (0, 1): Shape.SOUTH_WEST,
        (1, 0): Shape.NORTH_EAST,
        (1, 1): Shape.NORTH_WEST,
    }


def test_propagate_rejects_impossible_cell() -> None:
    """A dead end fits no shape."""
    with pytest.raises(ValueError, match="no shape fits"):
        propagate(parse_board(".#"))


def test_deduced_shapes_skip_undecided_cells() -> None:
    """Only the corners of the strip are known."""
    board = parse_board(STRIP_TEXT)
    assert deduced_shapes(board, propagate(board)) == dict(STRIP_CORNERS)


def test_deduced_shapes_omit_obstructions() -> None:
    """Obstructions have no shape."""
    board = parse_board(CIRCUIT_BOARD_TEXT)
    shapes = deduced_shapes(board, propagate(board))
    assert len(shapes) == EDGE_LINKS
    assert (1, 1) not in shapes
