"""Tests for the search record and link assignment."""

import pytest

from days.day09.solution.circuit.progress import BrokenCircuitError, Progress, assign, starting_progress
from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.linking import link_of
from lib.grid import Direction

pytestmark = pytest.mark.unit

ORIGIN = (0, 0)
TOP_LINK = link_of(ORIGIN, Direction.EAST)


def test_assign_merges_paths() -> None:
    """Two links in a row make one path with symmetric partners."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=9)
    far = (0, 2)
    assign(progress, TOP_LINK, connected=True)
    assign(progress, link_of(far, Direction.WEST), connected=True)
    assert progress.partners == {ORIGIN: far, far: ORIGIN}
    assert progress.connected_count == 2


def test_assign_rejects_a_contradiction() -> None:
    """A decided link cannot flip."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=4)
    assign(progress, TOP_LINK, connected=False)
    with pytest.raises(BrokenCircuitError, match="already"):
        assign(progress, TOP_LINK, connected=True)


def test_assign_rejects_a_subloop() -> None:
    """A subloop shorter than the goal is forbidden."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=6)
    corner = (1, 1)
    assign(progress, TOP_LINK, connected=True)
    assign(progress, link_of(corner, Direction.NORTH), connected=True)
    assign(progress, link_of(corner, Direction.WEST), connected=True)
    with pytest.raises(BrokenCircuitError, match="subloop"):
        assign(progress, link_of(ORIGIN, Direction.SOUTH), connected=True)


def test_copy_is_independent() -> None:
    """Changing a copy leaves the original alone."""
    progress = Progress(links={}, partners={}, connected_count=0, goal=4)
    assign(progress.copied(), TOP_LINK, connected=True)
    assert progress == Progress(links={}, partners={}, connected_count=0, goal=4)


def test_starting_progress_queues_traceable_cells() -> None:
    """Obstructions are not part of the goal."""
    progress = starting_progress(parse_board("..#\n..#"))
    assert progress.goal == 4
    assert ORIGIN in progress.pending
