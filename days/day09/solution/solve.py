"""Day 09 entry point — see output/PLAN.md."""

import random

from days.day09.solution.circuit.closing import circuit_shapes
from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.circuit.growth import random_circuit_text
from days.day09.solution.constants import UNIQUE_LIMIT
from days.day09.solution.traces.board import Board, parse_board
from days.day09.solution.traces.candidates import prune
from days.day09.solution.traces.linking import deduced_shapes, propagate
from days.day09.solution.traces.timing import total_print_time
from lib.answer import Answer

type Puzzle = Board


def parse(text: str) -> Puzzle:
    """Turn the raw puzzle input into the board."""
    return parse_board(text)


def part1(puzzle: Puzzle) -> Answer:
    """Total print time of all given and deduced traces."""
    return total_print_time(deduced_shapes(puzzle, propagate(puzzle)))


def part2(puzzle: Puzzle) -> Answer:
    """Total print time once all traces form one circuit."""
    return total_print_time(circuit_shapes(puzzle))


def brute1(puzzle: Puzzle) -> Answer:
    """Part 1 by pruning shape candidates."""
    candidates = prune(puzzle)
    decided_cells = [cell for cell, shapes in candidates.items() if len(shapes) == 1]
    return total_print_time({cell: min(candidates[cell], key=str) for cell in decided_cells})


def brute2(puzzle: Puzzle) -> Answer:
    """Part 2 by enumerating every filling."""
    solutions = circuit_solutions(puzzle, UNIQUE_LIMIT)
    if len(solutions) != 1:
        raise ValueError(f"expected exactly one circuit, found {len(solutions)}")
    return total_print_time(solutions[0])


def gen(rng: random.Random) -> str:
    """A random small board with one circuit."""
    return random_circuit_text(rng)
