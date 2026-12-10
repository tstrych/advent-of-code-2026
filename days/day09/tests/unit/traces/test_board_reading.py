"""Tests for parsing the board."""

import pytest

from days.day09.solution.traces.board import parse_board

pytestmark = pytest.mark.unit

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
SQUARE_CELLS = (
    (0, 0),
    (0, 1),
    (1, 0),
    (1, 1),
)
INSIDE_CASES = (
    ((2, 2), True),
    ((0, 0), True),
    ((3, 0), False),
    ((0, -1), False),
    ((-1, 1), False),
)


def test_parsed_board_size_and_tiles() -> None:
    """Height, width and tiles are readable."""
    board = parse_board(CIRCUIT_BOARD_TEXT)
    assert (board.height, board.width) == (3, 3)
    assert board.tile((1, 1)) == "#"
    assert board.tile((0, 2)) == "7"


@pytest.mark.parametrize(("cell", "expected"), INSIDE_CASES)
def test_inside(cell: tuple[int, int], *, expected: bool) -> None:
    """Only cells on the board are inside."""
    assert parse_board(CIRCUIT_BOARD_TEXT).inside(cell) is expected


def test_cells_are_row_major() -> None:
    """Cells come row by row."""
    board = parse_board(SQUARE_TEXT)
    assert tuple(board.cells()) == SQUARE_CELLS


def test_ragged_rows_are_rejected() -> None:
    """Rows of different width are named."""
    with pytest.raises(ValueError, match="row 1 has width 2, expected 3"):
        parse_board("F-7\n|#")


def test_unknown_chars_are_rejected() -> None:
    """Unknown tiles are named."""
    with pytest.raises(ValueError, match=r"row 0 has unexpected chars \['x'\]"):
        parse_board("F-x")


def test_outer_blank_lines_are_dropped() -> None:
    """Surrounding blank lines do not matter."""
    assert parse_board("\n\nF7\nLJ\n\n") == parse_board("F7\nLJ")
