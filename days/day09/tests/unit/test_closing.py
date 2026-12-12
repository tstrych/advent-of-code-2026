"""Tests for completing the circuit."""

import pytest

from days.day09.solution.circuit.closing import (
    circuit_shapes,
    complete,
    has_undecided,
    settle,
    undecided_link,
)
from days.day09.solution.circuit.progress import Progress, assign, starting_progress
from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.linking import link_of
from days.day09.solution.traces.shapes import Shape
from lib.grid import Direction

pytestmark = pytest.mark.unit


def test_settle_forbids_closing_a_subloop() -> None:
    """The link between the two ends of a short path is switched off."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=6)
    origin = (0, 0)
    corner = (1, 1)
    assign(progress, link_of(origin, Direction.EAST), connected=True)
    assign(progress, link_of(corner, Direction.NORTH), connected=True)
    assign(progress, link_of(corner, Direction.WEST), connected=True)
    settle(parse_board("...\n..."), progress, origin)
    assert progress.links[link_of(origin, Direction.SOUTH)] is False


def test_no_undecided_link_raises() -> None:
    """A finished board has nothing left to guess."""
    board = parse_board("F7\nLJ")
    progress = complete(board, starting_progress(board))
    assert not has_undecided(board, progress)
    with pytest.raises(LookupError):
        undecided_link(board, progress)


def test_complete_guesses_when_stalled() -> None:
    """A board with several circuits still yields one."""
    board = parse_board("....\n....\n....\n....")
    progress = complete(board, starting_progress(board))
    assert progress.connected_count == progress.goal


def test_complete_rejects_an_odd_board() -> None:
    """An odd board has no circuit."""
    board = parse_board("...\n...\n...")
    with pytest.raises(ValueError, match=r"circuit|shape|link|subloop"):
        complete(board, starting_progress(board))


def test_circuit_shapes_fills_a_square() -> None:
    """The smallest circuit is 2x2."""
    assert circuit_shapes(parse_board("..\n..")) == {
        (0, 0): Shape.SOUTH_EAST,
        (0, 1): Shape.SOUTH_WEST,
        (1, 0): Shape.NORTH_EAST,
        (1, 1): Shape.NORTH_WEST,
    }
