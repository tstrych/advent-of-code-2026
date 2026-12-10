"""Tests for shape candidate pruning."""

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.candidates import prune, starting_candidates
from days.day09.solution.traces.shapes import Shape

pytestmark = pytest.mark.unit


def test_starting_candidates_respect_edges() -> None:
    """No side leads off the board or into an obstruction."""
    candidates = starting_candidates(parse_board("..\n.#"))
    assert candidates[(0, 0)] == {Shape.SOUTH_EAST}
    assert (1, 1) not in candidates


def test_prune_deduces_a_circuit() -> None:
    """The last corner is forced."""
    candidates = prune(parse_board("F.\n.."))
    assert candidates[(1, 1)] == {Shape.NORTH_WEST}
