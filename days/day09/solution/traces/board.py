"""The board and its parser."""

from collections.abc import Iterator
from dataclasses import dataclass

from days.day09.solution.constants import DAMAGED, OBSTRUCTION
from days.day09.solution.traces.shapes import Shape
from lib.grid import Point
from lib.parsing import lines


@dataclass(frozen=True)
class Board:
    """Tiles kept as row strings."""

    tiles: tuple[str, ...]
    height: int
    width: int

    def tile(self, cell: Point) -> str:
        """The character at `cell`."""
        row, col = cell
        return self.tiles[row][col]

    def inside(self, cell: Point) -> bool:
        """Whether `cell` lies on the board."""
        row, col = cell
        return 0 <= row < self.height and 0 <= col < self.width

    def cells(self) -> Iterator[Point]:
        """All cells, row by row."""
        for row in range(self.height):
            yield from ((row, col) for col in range(self.width))

    def traceable(self, cell: Point) -> bool:
        """Whether `cell` is on the board and can hold a trace."""
        return self.inside(cell) and self.tile(cell) != OBSTRUCTION

    def traceable_cells(self) -> Iterator[Point]:
        """The cells that can hold a trace, row by row."""
        return filter(self.traceable, self.cells())


def parse_board(text: str) -> Board:
    """Parse equal-width rows of known tiles; ValueError names the offending row."""
    rows = tuple(lines(text))
    width = len(rows[0])
    allowed = {OBSTRUCTION, DAMAGED, *(shape.value for shape in Shape)}
    for row, line in enumerate(rows):
        if len(line) != width:
            raise ValueError(f"row {row} has width {len(line)}, expected {width}")
        unknown_chars = set(line) - allowed
        if unknown_chars:
            raise ValueError(f"row {row} has unexpected chars {sorted(unknown_chars)}, expected {sorted(allowed)}")
    return Board(rows, len(rows), width)
