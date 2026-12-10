"""Tests for random boards."""

import random

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.generation import random_board_text
from days.day09.solution.traces.linking import propagate

pytestmark = pytest.mark.unit


def test_random_boards_are_solvable() -> None:
    """Propagation never raises on them."""
    rounds = 200
    rng = random.Random(1)
    for _ in range(rounds):
        propagate(parse_board(random_board_text(rng)))
