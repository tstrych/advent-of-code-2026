"""Brute-force reference: arc consistency over shape candidates."""

from days.day09.solution.constants import DAMAGED
from days.day09.solution.traces.board import Board
from days.day09.solution.traces.shapes import Shape, opposite_side
from lib.grid import Direction, Point

type Candidates = dict[Point, frozenset[Shape]]


def _fits(board: Board, cell: Point, shape: Shape) -> bool:
    return all(board.traceable(side.step(cell)) for side in shape.sides)


def _starting_shapes(board: Board, cell: Point) -> frozenset[Shape]:
    tile = board.tile(cell)
    if tile != DAMAGED:
        return frozenset((Shape(tile),))
    return frozenset(shape for shape in Shape if _fits(board, cell, shape))


def starting_candidates(board: Board) -> Candidates:
    """The shapes possible at every non-obstruction cell before any pruning."""
    return {cell: _starting_shapes(board, cell) for cell in board.traceable_cells()}


def _offers(candidates: Candidates, cell: Point, side: Direction) -> set[bool]:
    other = side.step(cell)
    if other not in candidates:
        return {False}
    return {opposite_side(side) in shape.sides for shape in candidates[other]}


def _agrees(shape: Shape, offers: dict[Direction, set[bool]]) -> bool:
    return all((side in shape.sides) in offer for side, offer in offers.items())


def _supported(candidates: Candidates, cell: Point) -> frozenset[Shape]:
    offers = {side: _offers(candidates, cell, side) for side in Direction.orthogonal()}
    return frozenset(shape for shape in candidates[cell] if _agrees(shape, offers))


def prune(board: Board) -> Candidates:
    """Drop unsupported shapes at damaged cells until a full sweep changes nothing."""
    candidates = starting_candidates(board)
    damaged = [cell for cell in candidates if board.tile(cell) == DAMAGED]
    changed = True
    while changed:
        changed = False
        for cell in damaged:
            supported = _supported(candidates, cell)
            changed = changed or supported != candidates[cell]
            candidates[cell] = supported
    return candidates
