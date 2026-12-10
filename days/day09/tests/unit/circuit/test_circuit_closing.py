"""Tests for settling, guessing and completing the circuit."""

import pytest

from days.day09.solution.circuit.closing import (
    circuit_shapes,
    complete,
    has_undecided,
    run,
    settle,
    undecided_link,
)
from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.circuit.progress import BrokenCircuitError, starting_progress
from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
STRIP_TEXT = "....\n...."
ODD_TEXT = "...\n...\n..."
BIG_SQUARE_TEXT = "....\n....\n....\n...."
STRIP_CELLS = 8
BIG_SQUARE_CELLS = 16


@pytest.mark.parametrize("cell", [(-1, 0), (1, 1)])
def test_settle_skips_cells_without_traces(cell: tuple[int, int]) -> None:
    """Outside cells and obstructions change nothing."""
    board = parse_board(CIRCUIT_BOARD_TEXT)
    progress = starting_progress(board)
    before = dict(progress.links)
    settle(board, progress, cell)
    assert progress.links == before


def test_run_applies_the_subloop_rule() -> None:
    """The strip is solved without guessing."""
    board = parse_board(STRIP_TEXT)
    progress = starting_progress(board)
    run(board, progress)
    assert progress.links[((0, 1), (1, 1))] is False
    assert progress.connected_count == STRIP_CELLS
    assert not has_undecided(board, progress)


def test_undecided_link() -> None:
    """The first undecided link is chosen until none is left."""
    board = parse_board(SQUARE_TEXT)
    progress = starting_progress(board)
    assert undecided_link(board, progress) == ((0, 0), (0, 1))
    completed = complete(board, progress)
    with pytest.raises(LookupError, match="every link is decided, 4 of 4 connected"):
        undecided_link(board, completed)


def test_has_undecided() -> None:
    """Undecided links disappear once completed."""
    board = parse_board(SQUARE_TEXT)
    progress = starting_progress(board)
    assert has_undecided(board, progress)
    assert not has_undecided(board, complete(board, progress))


def test_guessing_finds_a_circuit() -> None:
    """A stalled board is solved by guessing."""
    board = parse_board(BIG_SQUARE_TEXT)
    shapes = circuit_shapes(board)
    assert len(shapes) == BIG_SQUARE_CELLS
    assert shapes in circuit_solutions(board, 10)


def test_propagation_fails_before_any_guess() -> None:
    """An odd board closes its perimeter early while propagating."""
    board = parse_board(ODD_TEXT)
    progress = starting_progress(board)
    with pytest.raises(BrokenCircuitError, match="subloop at") as caught:
        complete(board, progress)
    assert "no circuit through" not in str(caught.value)


def test_board_without_traces() -> None:
    """A lone obstruction is trivially complete."""
    assert circuit_shapes(parse_board("#")) == {}
