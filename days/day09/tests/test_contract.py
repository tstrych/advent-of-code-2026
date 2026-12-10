"""The deal contracts of the solution."""

import deal
import pytest

from days.day09.solution import solve
from days.day09.solution.circuit.enumeration import circuit_solutions, has_positive_limit
from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.shapes import Shape
from days.day09.solution.traces.timing import is_not_negative, total_print_time

pytestmark = pytest.mark.contract

EXAMPLE_ONE = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
STRIP_TEXT = "....\n...."
EXAMPLE_ONE_TOTAL = 50104
STRIP_TOTAL = 78078


def test_contracts_hold_on_literal_boards() -> None:
    """Solving with contracts on gives the expected totals."""
    board = solve.parse(EXAMPLE_ONE)
    assert solve.part1(board) == EXAMPLE_ONE_TOTAL
    assert solve.part2(board) == EXAMPLE_ONE_TOTAL
    assert solve.brute2(solve.parse(STRIP_TEXT)) == STRIP_TOTAL


def test_predicates() -> None:
    """The predicates accept and reject as documented."""
    board = parse_board(SQUARE_TEXT)
    assert is_not_negative(0)
    assert not is_not_negative(-8)
    assert has_positive_limit(board, 1)
    assert not has_positive_limit(board, 0)


def test_negative_total_breaks_the_postcondition() -> None:
    """A cell off the board can make the total negative."""
    with pytest.raises(deal.PostContractError):
        total_print_time({(-5, 0): Shape.VERTICAL})


def test_zero_limit_breaks_the_precondition() -> None:
    """A limit of zero is refused."""
    board = parse_board(SQUARE_TEXT)
    with pytest.raises(deal.PreContractError):
        circuit_solutions(board, 0)
