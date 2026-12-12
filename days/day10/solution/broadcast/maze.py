"""One robot's maze as transitions between int positions."""

from days.day10.solution.constants import OFFSETS
from days.day10.solution.region import Cell, Region, distances_from
from lib.records import Record

type Transitions = tuple[tuple[int, ...], ...]
type Predecessors = tuple[tuple[tuple[int, ...], ...], ...]


class MazeShapeError(ValueError):
    """A region does not split into mazes of one robot and one shelter each."""


class Maze(Record):
    """`transitions[direction][position]` is the position after that broadcast."""

    transitions: Transitions
    start: int
    shelter: int


def _only_shelter(region: Region, robot: Cell, index: dict[Cell, int]) -> Cell:
    robots = [cell for cell in region.robots if cell in index]
    shelters = [cell for cell in region.shelters if cell in index]
    if len(robots) != 1 or len(shelters) != 1:
        message = f"maze of robot {robot} holds {len(robots)} robots and {len(shelters)} shelters, expected 1 of each"
        raise MazeShapeError(message)
    return shelters[0]


def _target_position(cell: Cell, offset: tuple[int, int], index: dict[Cell, int]) -> int:
    row, col = cell
    row_offset, col_offset = offset
    target = (row + row_offset, col + col_offset)
    return index[target] if target in index else index[cell]


def _direction_transitions(
    cells: list[Cell],
    offset: tuple[int, int],
    index: dict[Cell, int],
) -> tuple[int, ...]:
    return tuple(_target_position(cell, offset, index) for cell in cells)


def _maze_of(region: Region, robot: Cell) -> Maze:
    cells = sorted(distances_from(region.walkable, robot))
    index = {cell: position for position, cell in enumerate(cells)}
    shelter = _only_shelter(region, robot, index)
    transitions = tuple(_direction_transitions(cells, offset, index) for offset in OFFSETS)
    return Maze(transitions=transitions, start=index[robot], shelter=index[shelter])


def mazes_of(region: Region) -> tuple[Maze, ...]:
    """The maze of every robot, in `region.robots` order."""
    if len(region.shelters) != len(region.robots):
        message = f"{len(region.shelters)} shelters for {len(region.robots)} robots, expected as many"
        raise MazeShapeError(message)
    return tuple(_maze_of(region, robot) for robot in region.robots)


def _inverted(ends: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    predecessors_of: list[list[int]] = [[] for _ in ends]
    for position, end in enumerate(ends):
        predecessors_of[end].append(position)
    return tuple(tuple(found) for found in predecessors_of)


def predecessors(maze: Maze) -> Predecessors:
    """For each direction and position, the positions that broadcast moves there."""
    return tuple(_inverted(ends) for ends in maze.transitions)
