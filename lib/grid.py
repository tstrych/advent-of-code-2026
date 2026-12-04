"""Grids of (row, col) tuples.

Directions are (d_row, d_col) offsets with the row growing downwards: `Direction.orthogonal()` lists them
clockwise from north, `Direction.with_diagonals()` adds the four diagonals after them.
"""

from collections.abc import Mapping
from enum import Enum
from typing import NamedTuple

from lib.parsing import lines

type Row = int
type Col = int
type Point = tuple[Row, Col]
type Grid = dict[Point, str]


class Direction(Enum):
    """The eight compass steps as (d_row, d_col) offsets; orthogonal ones first, each group clockwise."""

    NORTH = (-1, 0)
    EAST = (0, 1)
    SOUTH = (1, 0)
    WEST = (0, -1)
    NORTH_EAST = (-1, 1)
    SOUTH_EAST = (1, 1)
    SOUTH_WEST = (1, -1)
    NORTH_WEST = (-1, -1)

    @classmethod
    def orthogonal(cls) -> tuple[Direction, ...]:
        """N E S W."""
        return (cls.NORTH, cls.EAST, cls.SOUTH, cls.WEST)

    @classmethod
    def with_diagonals(cls) -> tuple[Direction, ...]:
        """N E S W, then NE SE SW NW."""
        return tuple(cls)

    @property
    def offset(self) -> Point:
        """The (d_row, d_col) step."""
        return self.value

    def step(self, point: Point, distance: int = 1) -> Point:
        """The point `distance` steps away in this direction; no bounds check."""
        row, col = point
        d_row, d_col = self.value
        return row + d_row * distance, col + d_col * distance


class EmptyGridError(ValueError):
    """The text holds no grid: it is empty or only blank lines."""


class ParsedGrid(NamedTuple):
    """A parsed grid: its cells by (row, col), its height (rows) and its width (the first row's length)."""

    cells: Grid
    height: int
    width: int


def grid_cells(text: str) -> Grid:
    """{(row, col): char} for every character of the text's lines; text without rows has no cells."""
    cells: Grid = {}
    for row, line in enumerate(lines(text)):
        cells.update({(row, col): char for col, char in enumerate(line)})
    return cells


def grid(text: str) -> ParsedGrid:
    """Return ({(row, col): char}, height, width); EmptyGridError for text without a single row."""
    if not text.strip("\n"):
        raise EmptyGridError(f"expected at least one row of cells, got {text!r}")
    rows = lines(text)
    return ParsedGrid(grid_cells(text), len(rows), len(rows[0]))


def moved(point: Point, offset: Point) -> Point:
    """`point` shifted by the (d_row, d_col) `offset`."""
    row, col = point
    d_row, d_col = offset
    return row + d_row, col + d_col


def offset_between(start: Point, end: Point) -> Point:
    """The (d_row, d_col) offset leading from `start` to `end`."""
    start_row, start_col = start
    end_row, end_col = end
    return end_row - start_row, end_col - start_col


def negated(offset: Point) -> Point:
    """The opposite offset (a half turn)."""
    d_row, d_col = offset
    return -d_row, -d_col


def grid_find(cells: Mapping[Point, str], char: str) -> list[Point]:
    """All positions holding `char`."""
    return [point for point, cell in cells.items() if cell == char]


def neighbors4(point: Point) -> list[Point]:
    """The 4 orthogonal neighbours (N E S W); no bounds check."""
    return [direction.step(point) for direction in Direction.orthogonal()]


def neighbors8(point: Point) -> list[Point]:
    """The 8 neighbours including diagonals; no bounds check."""
    return [direction.step(point) for direction in Direction.with_diagonals()]
