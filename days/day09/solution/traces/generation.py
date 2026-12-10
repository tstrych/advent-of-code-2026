"""Random solvable boards: disjoint rectangular subloops with damaged tiles."""

import random

from days.day09.solution.constants import (
    DAMAGED,
    GEN_DAMAGE_CHANCE,
    GEN_MAX_SIZE,
    GEN_MAX_SUBLOOPS,
    GEN_MIN_SIZE,
    GEN_TRIES,
    OBSTRUCTION,
)
from days.day09.solution.traces.shapes import Shape
from lib.grid import Point


def _edges(top_left: Point, bottom_right: Point) -> dict[Point, Shape]:
    top, left = top_left
    bottom, right = bottom_right
    inner_cols = range(left + 1, right)
    inner_rows = range(top + 1, bottom)
    edges = {(row, col): Shape.HORIZONTAL for row in (top, bottom) for col in inner_cols}
    edges.update({(row, col): Shape.VERTICAL for row in inner_rows for col in (left, right)})
    return edges


def _subloop(top_left: Point, bottom_right: Point) -> dict[Point, Shape]:
    top, left = top_left
    bottom, right = bottom_right
    subloop = _edges(top_left, bottom_right)
    subloop[top_left] = Shape.SOUTH_EAST
    subloop[(top, right)] = Shape.SOUTH_WEST
    subloop[(bottom, left)] = Shape.NORTH_EAST
    subloop[bottom_right] = Shape.NORTH_WEST
    return subloop


def _place_subloop(rng: random.Random, traces: dict[Point, Shape], height: int, width: int) -> None:
    for _ in range(GEN_TRIES):
        top, bottom = sorted(rng.sample(range(height), 2))
        left, right = sorted(rng.sample(range(width), 2))
        subloop = _subloop((top, left), (bottom, right))
        if traces.keys().isdisjoint(subloop):
            traces.update(subloop)
            return


def _tile(rng: random.Random, traces: dict[Point, Shape], cell: Point) -> str:
    if cell not in traces:
        return OBSTRUCTION
    return DAMAGED if rng.random() < GEN_DAMAGE_CHANCE else traces[cell].value


def _row_text(rng: random.Random, traces: dict[Point, Shape], row: int, width: int) -> str:
    return "".join(_tile(rng, traces, (row, col)) for col in range(width))


def random_board_text(rng: random.Random) -> str:
    """A small board that propagation never finds contradictory."""
    height = rng.randint(GEN_MIN_SIZE, GEN_MAX_SIZE)
    width = rng.randint(GEN_MIN_SIZE, GEN_MAX_SIZE)
    traces: dict[Point, Shape] = {}
    for _ in range(GEN_MAX_SUBLOOPS):
        _place_subloop(rng, traces, height, width)
    return "\n".join(_row_text(rng, traces, row, width) for row in range(height))
