"""Tests for the random circuit boards."""

import random

import pytest

from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.circuit.growth import random_circuit_text
from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("seed", range(5))
def test_random_circuit_is_unique(seed: int) -> None:
    """Generated boards are small and have one circuit."""
    board = parse_board(random_circuit_text(random.Random(seed)))
    assert 2 <= board.height <= 5
    assert 2 <= board.width <= 5
    assert len(circuit_solutions(board, 2)) == 1
