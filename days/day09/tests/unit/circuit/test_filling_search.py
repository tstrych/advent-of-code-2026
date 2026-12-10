"""Tests for the brute-force circuit search."""

import pytest

from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.shapes import Shape

pytestmark = pytest.mark.unit

STRIP_TEXT = "....\n...."
ODD_TEXT = "...\n...\n..."
BIG_SQUARE_TEXT = "....\n....\n....\n...."
BIG_SQUARE_CIRCUITS = 6
PERIMETER = (
    ((0, 0), Shape.SOUTH_EAST),
    ((0, 1), Shape.HORIZONTAL),
    ((0, 2), Shape.HORIZONTAL),
    ((0, 3), Shape.SOUTH_WEST),
    ((1, 0), Shape.NORTH_EAST),
    ((1, 1), Shape.HORIZONTAL),
    ((1, 2), Shape.HORIZONTAL),
    ((1, 3), Shape.NORTH_WEST),
)


def test_strip_has_one_circuit() -> None:
    """The only circuit is the perimeter."""
    assert circuit_solutions(parse_board(STRIP_TEXT), 5) == [dict(PERIMETER)]


def test_limit_caps_the_solutions() -> None:
    """The 4x4 board has six circuits."""
    board = parse_board(BIG_SQUARE_TEXT)
    assert len(circuit_solutions(board, 10)) == BIG_SQUARE_CIRCUITS
    assert len(circuit_solutions(board, 2)) == 2


@pytest.mark.parametrize("text", ["F7F7\nLJLJ", ODD_TEXT])
def test_no_single_circuit(text: str) -> None:
    """Two subloops or an odd board give no solution."""
    assert circuit_solutions(parse_board(text), 5) == []
