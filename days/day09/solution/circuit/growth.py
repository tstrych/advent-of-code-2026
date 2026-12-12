"""Random boards with exactly one circuit."""

import random

from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.constants import (
    DAMAGED,
    GEN_CIRCUIT_SIZE,
    GEN_DAMAGE_CHANCE,
    GEN_GROWTH_STEPS,
    GEN_MIN_SIZE,
    OBSTRUCTION,
    UNIQUE_LIMIT,
)
from days.day09.solution.traces.board import Board, parse_board
from days.day09.solution.traces.shapes import shape_with_sides
from lib.grid import Direction, Point


def _side_towards(cell: Point, neighbour: Point) -> Direction:
    row, col = cell
    next_row, next_col = neighbour
    return Direction((next_row - row, next_col - col))


def _grow(rng: random.Random, circuit: tuple[Point, ...], board: Board) -> tuple[Point, ...]:
    cut = rng.randrange(len(circuit)) + 1
    first = circuit[cut - 1]
    second = circuit[cut % len(circuit)]
    sides = (Direction.EAST, Direction.WEST)
    if first[0] == second[0]:
        sides = (Direction.NORTH, Direction.SOUTH)
    side = rng.choice(sides)
    detour = side.step(first), side.step(second)
    if all(board.inside(cell) and cell not in circuit for cell in detour):
        return (*circuit[:cut], *detour, *circuit[cut:])
    return circuit


def _random_circuit(rng: random.Random, board: Board) -> tuple[Point, ...]:
    row = rng.randrange(board.height - 1)
    col = rng.randrange(board.width - 1)
    right = col + 1
    bottom = row + 1
    circuit: tuple[Point, ...] = ((row, col), (row, right), (bottom, right), (bottom, col))
    for _ in range(GEN_GROWTH_STEPS):
        circuit = _grow(rng, circuit, board)
    return circuit


def _circuit_tiles(circuit: tuple[Point, ...]) -> dict[Point, str]:
    previous_cells = (circuit[-1], *circuit[:-1])
    following_cells = (*circuit[1:], circuit[0])
    tiles: dict[Point, str] = {}
    for cell, before, after in zip(circuit, previous_cells, following_cells, strict=True):
        sides = frozenset((_side_towards(cell, before), _side_towards(cell, after)))
        tiles[cell] = shape_with_sides(sides).value
    return tiles


def _row_text(tiles: dict[Point, str], row: int, width: int) -> str:
    return "".join(tiles.get((row, col), OBSTRUCTION) for col in range(width))


def _render(tiles: dict[Point, str], board: Board) -> str:
    return "\n".join(_row_text(tiles, row, board.width) for row in range(board.height))


def _is_unique(text: str) -> bool:
    return len(circuit_solutions(parse_board(text), UNIQUE_LIMIT)) == 1


def random_circuit_text(rng: random.Random) -> str:
    """A small damaged board whose circuit is unique."""
    height = rng.randint(GEN_MIN_SIZE, GEN_CIRCUIT_SIZE)
    width = rng.randint(GEN_MIN_SIZE, GEN_CIRCUIT_SIZE)
    board = Board(tiles=(OBSTRUCTION * width,) * height, height=height, width=width)
    circuit = _random_circuit(rng, board)
    tiles = _circuit_tiles(circuit)
    for cell in rng.sample(circuit, len(circuit)):
        if rng.random() < GEN_DAMAGE_CHANCE:
            damaged = {**tiles, cell: DAMAGED}
            if _is_unique(_render(damaged, board)):
                tiles = damaged
    return _render(tiles, board)
