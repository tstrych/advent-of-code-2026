"""Square counting at any rotation, with a brute-force reference."""

import random
from itertools import combinations, product

from days.day03.solution.constants import (
    EDGES_PER_SQUARE,
    GEN_MAX_SIZE,
    GEN_MIN_SIZE,
    GROUND,
    TREE,
)
from days.day03.solution.squares import Trees
from lib.grid import Point

type Offset = tuple[int, int]


def quarter_turn(offset: Offset) -> Offset:
    """Rotate an offset by 90 degrees."""
    d_row, d_col = offset
    return d_col, -d_row


def squares_on_edge(trees: Trees, first: Point, second: Point) -> int:
    """Count the squares (0 to 2) with this side and trees on the other two corners."""
    turn = quarter_turn(_between(first, second))
    back = quarter_turn(quarter_turn(turn))
    return sum(1 for shift in (turn, back) if _has_far_side(trees, first, second, shift))


def count_rotated_squares(trees: Trees) -> int:
    """Count squares of any rotation with a tree on all four corners."""
    pairs = combinations(sorted(trees), 2)
    edge_hits = sum(squares_on_edge(trees, first, second) for first, second in pairs)
    return edge_hits // EDGES_PER_SQUARE


def count_by_corner_and_side(trees: Trees) -> int:
    """Brute reference: try every corner with every downward side vector."""
    if not trees:
        return 0
    corners = product(trees, _downward_sides(trees))
    return sum(1 for corner, side in corners if _has_corners(trees, corner, side))


def random_map(rng: random.Random) -> str:
    """Generate a small random square map."""
    size = rng.randint(GEN_MIN_SIZE, GEN_MAX_SIZE)
    return "".join(f"{_random_row(rng, size)}\n" for _ in range(size))


def _random_row(rng: random.Random, size: int) -> str:
    """Generate one row of trees and ground."""
    cells = rng.choices((TREE, GROUND), k=size)
    return "".join(cells)


def _downward_sides(trees: Trees) -> tuple[Offset, ...]:
    """Every side vector pointing down that could fit among the trees."""
    rows, cols = zip(*trees, strict=True)
    reach = max(rows) + max(cols)
    return tuple(product(range(1, reach + 1), range(reach + 1)))


def _between(start: Point, end: Point) -> Offset:
    """Offset leading from one point to another."""
    start_row, start_col = start
    end_row, end_col = end
    return end_row - start_row, end_col - start_col


def _shifted(point: Point, shift: Offset) -> Point:
    """Move a point by an offset."""
    row, col = point
    d_row, d_col = shift
    return row + d_row, col + d_col


def _has_far_side(trees: Trees, first: Point, second: Point, shift: Offset) -> bool:
    """Whether both ends of the opposite side are trees."""
    if _shifted(first, shift) not in trees:
        return False
    return _shifted(second, shift) in trees


def _has_corners(trees: Trees, corner: Point, side: Offset) -> bool:
    """Whether the three other corners of this square are trees."""
    turn = quarter_turn(side)
    along = _shifted(corner, side)
    others = (along, _shifted(along, turn), _shifted(corner, turn))
    return all(other in trees for other in others)
