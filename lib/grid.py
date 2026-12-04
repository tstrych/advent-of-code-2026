"""Grids of (row, col) tuples.

Directions are (d_row, d_col) offsets with the row growing downwards; `DIRS4` lists them
clockwise from north.
"""

from __future__ import annotations

from collections.abc import Mapping

from lib.parsing import lines

type Row = int
type Col = int
type Point = tuple[Row, Col]
type Grid = dict[Point, str]

NORTH: Point = (-1, 0)
EAST: Point = (0, 1)
SOUTH: Point = (1, 0)
WEST: Point = (0, -1)
DIRS4: tuple[Point, ...] = (NORTH, EAST, SOUTH, WEST)
NORTH_EAST: Point = (-1, 1)
SOUTH_EAST: Point = (1, 1)
SOUTH_WEST: Point = (1, -1)
NORTH_WEST: Point = (-1, -1)
DIRS8: tuple[Point, ...] = (*DIRS4, NORTH_EAST, SOUTH_EAST, SOUTH_WEST, NORTH_WEST)


def grid(text: str) -> tuple[Grid, int, int]:
    """Return ({(row, col): char}, height, width)."""
    rows = lines(text)
    cells: Grid = {}
    for row, line in enumerate(rows):
        cells.update({(row, col): char for col, char in enumerate(line)})
    return cells, len(rows), len(rows[0])


def grid_find(cells: Mapping[Point, str], char: str) -> list[Point]:
    """All positions holding `char`."""
    return [point for point, cell in cells.items() if cell == char]


def nbrs4(point: Point) -> list[Point]:
    """The 4 orthogonal neighbours (N E S W); no bounds check."""
    row, col = point
    return [(row + d_row, col + d_col) for d_row, d_col in DIRS4]


def nbrs8(point: Point) -> list[Point]:
    """The 8 neighbours including diagonals; no bounds check."""
    row, col = point
    return [(row + d_row, col + d_col) for d_row, d_col in DIRS8]
