"""Literal boards through parse and both parts."""

import pytest

from days.day09.solution import solve
from days.day09.solution.circuit.progress import BrokenCircuitError

pytestmark = pytest.mark.functional

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
STRIP_TEXT = "....\n...."
TWIN_SUBLOOPS_TEXT = "F7..\nLJ.."
ODD_TEXT = "...\n...\n..."
TWIN_SUBLOOPS_TOTAL = 112120


@pytest.mark.parametrize(
    ("text", "first", "second"),
    [
        (SQUARE_TEXT, 20060, 20060),
        ("F7\nLJ", 20060, 20060),
        ("F-7\nL.J", 46069, 46069),
        ("...\n...", 46069, 46069),
        (STRIP_TEXT, 60060, 78078),
        (CIRCUIT_BOARD_TEXT, 50104, 50104),
        ("#", 0, 0),
    ],
)
def test_totals(text: str, first: int, second: int) -> None:
    """Both parts give the hand-computed totals."""
    board = solve.parse(text)
    assert solve.part1(board) == first
    assert solve.part2(board) == second


def test_twin_subloops() -> None:
    """Part 1 counts both subloops, part 2 cannot join them."""
    board = solve.parse(TWIN_SUBLOOPS_TEXT)
    assert solve.part1(board) == TWIN_SUBLOOPS_TOTAL
    with pytest.raises(BrokenCircuitError, match="subloop"):
        solve.part2(board)


def test_unfillable_cell_fails_part1() -> None:
    """A damaged cell between obstructions fits no shape."""
    board = solve.parse("#.#")
    with pytest.raises(ValueError, match=r"no shape fits damaged cell \(0, 1\)"):
        solve.part1(board)


def test_lone_damaged_cell_fails_part2() -> None:
    """A single damaged cell fits no shape."""
    board = solve.parse(".")
    with pytest.raises(ValueError, match="no shape fits"):
        solve.part2(board)


def test_contradicting_trace_fails_part1() -> None:
    """A trace into an obstruction parses but cannot be solved."""
    board = solve.parse("F#")
    with pytest.raises(ValueError, match="tiles disagree"):
        solve.part1(board)


def test_odd_board_fails_part2() -> None:
    """No circuit covers an odd number of cells."""
    board = solve.parse(ODD_TEXT)
    with pytest.raises(BrokenCircuitError):
        solve.part2(board)
