"""Grids of (row, col) tuples.

Directions are (d_row, d_col) offsets with the row growing downwards: `Direction.orthogonal()` lists them
clockwise from north, `Direction.with_diagonals()` adds the four diagonals after them.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum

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


def neighbors4(point: Point) -> list[Point]:
    """The 4 orthogonal neighbours (N E S W); no bounds check."""
    return [direction.step(point) for direction in Direction.orthogonal()]


def neighbors8(point: Point) -> list[Point]:
    """The 8 neighbours including diagonals; no bounds check."""
    return [direction.step(point) for direction in Direction.with_diagonals()]
