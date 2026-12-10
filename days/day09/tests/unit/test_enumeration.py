"""Tests for the exhaustive circuit search."""

import pytest

from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit


def test_finds_the_single_square_circuit() -> None:
    """A 2x2 damaged board has one circuit."""
    assert len(circuit_solutions(parse_board("..\n.."), 5)) == 1


def test_two_subloops_are_not_one_circuit() -> None:
    """Disjoint subloops are rejected."""
    assert not circuit_solutions(parse_board("F7F7\nLJLJ"), 5)


def test_stops_at_the_limit() -> None:
    """A 4x4 board has several circuits."""
    board = parse_board("....\n....\n....\n....")
    assert len(circuit_solutions(board, 2)) == 2
