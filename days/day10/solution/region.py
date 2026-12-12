"""One region of the input, its parser and its distances."""

from days.day10.solution.constants import CRYSTAL, ROBOT, SHELTER
from lib.grid import grid_cells, neighbors4
from lib.records import Record
from lib.search import bfs

type Cell = tuple[int, int]


class Region(Record):
    """A region's walkable cells, robot starts and shelters."""

    walkable: frozenset[Cell]
    robots: tuple[Cell, ...]
    shelters: tuple[Cell, ...]


def _cells_marked(cells: dict[Cell, str], mark: str) -> tuple[Cell, ...]:
    return tuple(sorted(cell for cell, char in cells.items() if char == mark))


def parse_region(text: str) -> Region:
    """Parse one region."""
    cells = grid_cells(text)
    walkable = frozenset(cell for cell, char in cells.items() if char != CRYSTAL)
    return Region(walkable=walkable, robots=_cells_marked(cells, ROBOT), shelters=_cells_marked(cells, SHELTER))


def distances_from(walkable: frozenset[Cell], start: Cell) -> dict[Cell, int]:
    """Fewest moves from `start` to every cell reachable through walkable cells."""
    return bfs(start, lambda cell: (near for near in neighbors4(cell) if near in walkable))
