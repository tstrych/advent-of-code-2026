"""The trace and circuit modules working together."""

import pytest

from days.day09.solution.circuit.closing import complete, run
from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.circuit.progress import starting_progress
from days.day09.solution.traces.board import Board, parse_board
from days.day09.solution.traces.candidates import prune
from days.day09.solution.traces.linking import deduced_shapes, links_around, propagate
from days.day09.solution.traces.shapes import Shape
from lib.grid import Point

pytestmark = pytest.mark.component

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
STRIP_TEXT = "....\n...."
TWIN_SUBLOOPS_TEXT = "F7..\nLJ.."
BIG_SQUARE_TEXT = "....\n....\n....\n...."
BIG_SQUARE_CELLS = 16


def _pruned_to_one(board: Board) -> dict[Point, Shape]:
    decided: dict[Point, Shape] = {}
    for cell, shapes in prune(board).items():
        if len(shapes) == 1:
            decided[cell] = min(shapes, key=str)
    return decided


@pytest.mark.parametrize("text", [STRIP_TEXT, "...\n...", CIRCUIT_BOARD_TEXT, TWIN_SUBLOOPS_TEXT])
def test_pruning_agrees_with_propagation(text: str) -> None:
    """Both deductions decide the same cells the same way."""
    board = parse_board(text)
    assert _pruned_to_one(board) == deduced_shapes(board, propagate(board))


@pytest.mark.parametrize("text", [STRIP_TEXT, CIRCUIT_BOARD_TEXT])
def test_settling_alone_completes_the_circuit(text: str) -> None:
    """Without guessing the record matches enumeration."""
    board = parse_board(text)
    progress = starting_progress(board)
    run(board, progress)
    assert deduced_shapes(board, progress.links) == circuit_solutions(board, 2)[0]
    assert progress.connected_count == progress.goal


def test_search_decides_every_link() -> None:
    """Guessing leaves nothing undecided."""
    board = parse_board(BIG_SQUARE_TEXT)
    progress = complete(board, starting_progress(board))
    every_link = {link for cell in board.cells() for link in links_around(cell).values()}
    assert progress.connected_count == BIG_SQUARE_CELLS
    assert every_link <= progress.links.keys()
