"""Tests for the shape candidates and their pruning."""

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.candidates import prune, starting_candidates
from days.day09.solution.traces.shapes import Shape

pytestmark = pytest.mark.unit

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
STRIP_TEXT = "....\n...."
SQUARE_CANDIDATES = (
    ((0, 0), frozenset((Shape.SOUTH_EAST,))),
    ((0, 1), frozenset((Shape.SOUTH_WEST,))),
    ((1, 0), frozenset((Shape.NORTH_EAST,))),
    ((1, 1), frozenset((Shape.NORTH_WEST,))),
)
TOP_MIDDLE = (0, 1)


def test_starting_candidates_respect_edges() -> None:
    """No side leads off the board or into an obstruction."""
    candidates = starting_candidates(parse_board("..\n.#"))
    assert candidates[(0, 0)] == {Shape.SOUTH_EAST}
    assert (1, 1) not in candidates


def test_starting_candidates_of_the_square() -> None:
    """Corner cells have one possible shape."""
    assert starting_candidates(parse_board(SQUARE_TEXT)) == dict(SQUARE_CANDIDATES)


def test_candidates_at_edges_and_obstructions() -> None:
    """Edges limit shapes and obstructions are omitted."""
    damaged_board = starting_candidates(parse_board("...\n..."))
    assert damaged_board[TOP_MIDDLE] == {Shape.HORIZONTAL, Shape.SOUTH_EAST, Shape.SOUTH_WEST}
    circuit_board = starting_candidates(parse_board(CIRCUIT_BOARD_TEXT))
    assert (1, 1) not in circuit_board
    assert circuit_board[(1, 0)] == {Shape.VERTICAL}


def test_prune_deduces_a_circuit() -> None:
    """The last corner is forced."""
    candidates = prune(parse_board("F.\n.."))
    assert candidates[(1, 1)] == {Shape.NORTH_WEST}


def test_prune_decides_what_it_can() -> None:
    """Pruning leaves undecidable cells with two candidates."""
    assert prune(parse_board("...\n..."))[TOP_MIDDLE] == {Shape.HORIZONTAL}
    assert prune(parse_board(STRIP_TEXT))[TOP_MIDDLE] == {Shape.HORIZONTAL, Shape.SOUTH_WEST}
