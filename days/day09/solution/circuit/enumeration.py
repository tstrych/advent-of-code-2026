"""Brute force: try every shape of every damaged cell."""

from collections.abc import Iterator, Mapping
from itertools import islice

import deal

from days.day09.solution.constants import DAMAGED
from days.day09.solution.traces.board import Board
from days.day09.solution.traces.shapes import Shape, opposite_side
from lib.grid import Direction, Point


def _agrees(shapes: Mapping[Point, Shape], cell: Point, shape: Shape, side: Direction) -> bool:
    neighbour = side.step(cell)
    offered = neighbour in shapes and opposite_side(side) in shapes[neighbour].sides
    return offered == (side in shape.sides)


def _fits(board: Board, shapes: Mapping[Point, Shape], cell: Point, shape: Shape) -> bool:
    behind = (Direction.NORTH, Direction.WEST)
    if not all(_agrees(shapes, cell, shape, side) for side in behind):
        return False
    ahead = shape.sides.difference(behind)
    return all(board.traceable(side.step(cell)) for side in ahead)


def _options(tile: str) -> tuple[Shape, ...]:
    return tuple(Shape) if tile == DAMAGED else (Shape(tile),)


type Filling = dict[Point, Shape]


def _fillings(board: Board, cells: tuple[Point, ...], shapes: Filling) -> Iterator[Filling]:
    if len(shapes) == len(cells):
        yield dict(shapes)
        return
    cell = cells[len(shapes)]
    for shape in _options(board.tile(cell)):
        if _fits(board, shapes, cell, shape):
            yield from _fillings(board, cells, {**shapes, cell: shape})


def _is_one_circuit(shapes: Mapping[Point, Shape]) -> bool:
    start = next(iter(shapes))
    heading = min(shapes[start].sides, key=lambda side: side.name)
    cell = heading.step(start)
    visited = 1
    while cell != start:
        onward = shapes[cell].sides - {opposite_side(heading)}
        heading = next(iter(onward))
        cell = heading.step(cell)
        visited += 1
    return visited == len(shapes)


def has_positive_limit(_board: Board, limit: int) -> bool:
    """At least one solution must be asked for on any board."""
    return limit >= 1


@deal.pre(has_positive_limit)
def circuit_solutions(board: Board, limit: int) -> list[dict[Point, Shape]]:
    """Up to `limit` ways to fill the board with one circuit."""
    cells = tuple(board.traceable_cells())
    circuits = filter(_is_one_circuit, _fillings(board, cells, {}))
    return list(islice(circuits, limit))
