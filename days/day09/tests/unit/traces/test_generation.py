"""Tests for the random boards."""

import random

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.generation import random_board_text
from days.day09.solution.traces.linking import propagate

pytestmark = pytest.mark.unit


def test_random_boards_propagate() -> None:
    """Propagation never raises on a long run of boards."""
    rounds = 200
    rng = random.Random(1)
    for _ in range(rounds):
        propagate(parse_board(random_board_text(rng)))


@pytest.mark.parametrize("seed", range(10))
def test_random_boards_are_solvable(seed: int) -> None:
    """Generated boards are small, well formed and consistent."""
    board = parse_board(random_board_text(random.Random(seed)))
    assert 2 <= board.height <= 6
    assert 2 <= board.width <= 6
    assert set("".join(board.tiles)) <= set("#.|-F7LJ")
    assert propagate(board)
