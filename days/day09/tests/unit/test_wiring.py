"""Tests for the entry point wiring."""

import random

import pytest

from days.day09.solution import solve

pytestmark = pytest.mark.unit

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
STRIP_TEXT = "....\n...."
ODD_TEXT = "...\n...\n..."
BIG_SQUARE_TEXT = "....\n....\n....\n...."
CIRCUIT_BOARD_TOTAL = 50104
STRIP_PART1_TOTAL = 60060
STRIP_PART2_TOTAL = 78078


def test_brute_part1() -> None:
    """Pruning gives the part 1 totals."""
    assert solve.brute1(solve.parse(CIRCUIT_BOARD_TEXT)) == CIRCUIT_BOARD_TOTAL
    assert solve.brute1(solve.parse(STRIP_TEXT)) == STRIP_PART1_TOTAL


def test_brute_part2() -> None:
    """Enumeration gives the part 2 total."""
    assert solve.brute2(solve.parse(STRIP_TEXT)) == STRIP_PART2_TOTAL


@pytest.mark.parametrize(("text", "found"), [(ODD_TEXT, 0), (BIG_SQUARE_TEXT, 2)])
def test_brute_part2_needs_one_circuit(text: str, found: int) -> None:
    """No circuit or several are rejected."""
    board = solve.parse(text)
    with pytest.raises(ValueError, match=f"expected exactly one circuit, found {found}"):
        solve.brute2(board)


def test_generated_board_parses() -> None:
    """The generator yields a small board."""
    board = solve.parse(solve.gen(random.Random(3)))
    assert 2 <= board.height <= 5
    assert 2 <= board.width <= 5
