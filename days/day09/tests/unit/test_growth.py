"""Tests for random single-circuit boards."""

import random

import pytest

from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.circuit.growth import random_circuit_text
from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("seed", range(10))
def test_board_has_exactly_one_circuit(seed: int) -> None:
    """Damage never makes the circuit ambiguous."""
    board = parse_board(random_circuit_text(random.Random(seed)))
    assert len(circuit_solutions(board, 2)) == 1
