"""Tests for the board."""

import pytest

from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit


def test_parse_board_keeps_rows() -> None:
    """Tiles, size and cells."""
    board = parse_board("F7\n.#\n")
    cells = list(board.cells())
    assert (board.height, board.width) == (2, 2)
    assert board.tile((1, 1)) == "#"
    assert board.inside((1, 1))
    assert not board.inside((2, 0))
    assert cells == [(0, 0), (0, 1), (1, 0), (1, 1)]


def test_traceable_cells() -> None:
    """Obstructions and outside cells hold no trace."""
    board = parse_board("F7\n.#")
    assert board.traceable((1, 0))
    assert not board.traceable((1, 1))
    assert not board.traceable((0, 2))
    cells = list(board.traceable_cells())
    assert cells == [(0, 0), (0, 1), (1, 0)]


@pytest.mark.parametrize("text", ["F7\n.", "F7\n.x"])
def test_parse_board_rejects_bad_rows(text: str) -> None:
    """The offending row is named."""
    with pytest.raises(ValueError, match="row 1"):
        parse_board(text)
