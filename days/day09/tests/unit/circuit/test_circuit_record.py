"""Tests for the search record."""

import pytest

from days.day09.solution.circuit.progress import BrokenCircuitError, Progress, assign, starting_progress
from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
TWIN_SUBLOOPS_TEXT = "F7..\nLJ.."

TOP_LEFT = (0, 0)
TOP_RIGHT = (0, 1)
BOTTOM_LEFT = (1, 0)
BOTTOM_RIGHT = (1, 1)
TOP_LINK = (TOP_LEFT, TOP_RIGHT)
RIGHT_LINK = (TOP_RIGHT, BOTTOM_RIGHT)
BOTTOM_LINK = (BOTTOM_LEFT, BOTTOM_RIGHT)
LEFT_LINK = (TOP_LEFT, BOTTOM_LEFT)
THREE_SIDES = (TOP_LINK, RIGHT_LINK, BOTTOM_LINK)

TOP_ENDS = ((TOP_LEFT, TOP_RIGHT), (TOP_RIGHT, TOP_LEFT))
CORNER_ENDS = ((TOP_LEFT, BOTTOM_RIGHT), (BOTTOM_RIGHT, TOP_LEFT))
SIDE_ENDS = ((TOP_LEFT, BOTTOM_LEFT), (BOTTOM_LEFT, TOP_LEFT))

SQUARE_LINKS = 4
CIRCUIT_BOARD_CELLS = 8


def _three_sides(goal: int) -> Progress:
    progress = Progress(links={}, partners={}, connected_count=0, goal=goal)
    for link in THREE_SIDES:
        assign(progress, link, connected=True)
    return progress


def test_joining_paths_updates_partners() -> None:
    """Each joined link moves the ends of the path."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=SQUARE_LINKS)
    assign(progress, TOP_LINK, connected=True)
    assert progress.partners == dict(TOP_ENDS)
    assert progress.connected_count == 1
    assign(progress, RIGHT_LINK, connected=True)
    assert progress.partners == dict(CORNER_ENDS)
    assign(progress, BOTTOM_LINK, connected=True)
    assert progress.partners == dict(SIDE_ENDS)


def test_closing_the_whole_circuit() -> None:
    """The last link may close the circuit."""
    progress = _three_sides(SQUARE_LINKS)
    assert progress.connected_count == len(THREE_SIDES)
    assign(progress, LEFT_LINK, connected=True)
    assert progress.connected_count == SQUARE_LINKS
    assert progress.partners == dict(SIDE_ENDS)


def test_closing_early_is_a_subloop() -> None:
    """Closing before every cell is covered fails."""
    progress = _three_sides(SQUARE_LINKS + 1)
    with pytest.raises(BrokenCircuitError, match=r"subloop at \(\(0, 0\), \(1, 0\)\)"):
        assign(progress, LEFT_LINK, connected=True)


def test_assigning_a_switched_off_link() -> None:
    """A False link joins nothing but queues its cells."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=SQUARE_LINKS)
    assign(progress, TOP_LINK, connected=False)
    assert progress.links == {TOP_LINK: False}
    assert progress.connected_count == 0
    assert progress.partners == {}
    assert set(progress.pending) == set(TOP_LINK)


def test_reassigning_a_link() -> None:
    """The same value is ignored and the other value fails."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=SQUARE_LINKS)
    assign(progress, TOP_LINK, connected=True)
    waiting = len(progress.pending)
    assign(progress, TOP_LINK, connected=True)
    assert len(progress.pending) == waiting
    with pytest.raises(BrokenCircuitError, match="already decided the other way"):
        assign(progress, TOP_LINK, connected=False)
    assert issubclass(BrokenCircuitError, ValueError)


def test_copy_matches_the_original() -> None:
    """A copy holds the same record with nothing pending."""
    original = _three_sides(SQUARE_LINKS + 1)
    duplicate = original.copied()
    assert duplicate.links == original.links
    assert duplicate.partners == original.partners
    assert duplicate.connected_count == original.connected_count
    assert not duplicate.pending


def test_copy_is_independent() -> None:
    """Changing a copy leaves the original alone."""
    original = _three_sides(SQUARE_LINKS + 1)
    duplicate = original.copied()
    duplicate.links.clear()
    duplicate.partners.clear()
    assert len(original.links) == len(THREE_SIDES)
    assert original.partners == dict(SIDE_ENDS)


def test_given_circuit_closes() -> None:
    """The given circuit closes on its last link."""
    progress = starting_progress(parse_board(CIRCUIT_BOARD_TEXT))
    assert progress.goal == CIRCUIT_BOARD_CELLS
    assert progress.connected_count == CIRCUIT_BOARD_CELLS


def test_given_subloop_is_rejected() -> None:
    """A given subloop beside other traces cannot be one circuit."""
    board = parse_board(TWIN_SUBLOOPS_TEXT)
    with pytest.raises(BrokenCircuitError, match="subloop"):
        starting_progress(board)
