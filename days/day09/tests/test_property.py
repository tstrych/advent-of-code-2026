"""Properties over random boards."""

import random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day09.solution import solve
from days.day09.solution.circuit.closing import circuit_shapes
from days.day09.solution.circuit.enumeration import circuit_solutions
from days.day09.solution.traces.board import Board, parse_board
from days.day09.solution.traces.generation import random_board_text
from days.day09.solution.traces.linking import deduced_shapes, link_of, propagate
from days.day09.solution.traces.shapes import Shape
from days.day09.solution.traces.timing import total_print_time
from lib.grid import Direction, Point, negated

pytestmark = pytest.mark.property

SEED_LIMIT = 4294967295
SLOW_EXAMPLES = 20
BOARD_EXAMPLES = 30
FAST_EXAMPLES = 50
MAX_SHAPES = 20
FARTHEST = 50
NEAR = 5
TRACE_CHARS = "#|-F7LJ"
NOT_TRACES = frozenset("#.")

SEEDS = st.integers(0, SEED_LIMIT)
OFFSETS = st.integers(-NEAR, NEAR)
CELLS = st.tuples(OFFSETS, OFFSETS)
DISTANCES = st.integers(0, FARTHEST)
PLACED_CELLS = st.tuples(DISTANCES, DISTANCES)
PLACED_SHAPES = st.dictionaries(PLACED_CELLS, st.sampled_from(Shape), max_size=MAX_SHAPES)
SIDE_LENGTHS = st.integers(1, 4)


@st.composite
def trace_boards(draw: st.DrawFn) -> str:
    """Equal-width rows of given traces and obstructions."""
    height = draw(SIDE_LENGTHS)
    width = draw(SIDE_LENGTHS)
    row = st.text(alphabet=TRACE_CHARS, min_size=width, max_size=width)
    return "\n".join(draw(st.lists(row, min_size=height, max_size=height)))


def _circuit_board(seed: int) -> Board:
    return solve.parse(solve.gen(random.Random(seed)))


def _given_traces(board: Board) -> dict[Point, Shape]:
    tiles = ((cell, board.tile(cell)) for cell in board.cells())
    return {cell: Shape(tile) for cell, tile in tiles if tile not in NOT_TRACES}


@settings(max_examples=BOARD_EXAMPLES, deadline=None)
@given(SEEDS)
def test_part1_matches_pruning(seed: int) -> None:
    """Propagation agrees with pruning on circuit boards."""
    board = _circuit_board(seed)
    assert solve.part1(board) == solve.brute1(board)


@settings(max_examples=BOARD_EXAMPLES, deadline=None)
@given(SEEDS)
def test_part1_matches_pruning_on_subloops(seed: int) -> None:
    """Propagation agrees with pruning on multi-subloop boards."""
    board = solve.parse(random_board_text(random.Random(seed)))
    assert solve.part1(board) == solve.brute1(board)


@settings(max_examples=SLOW_EXAMPLES, deadline=None)
@given(SEEDS)
def test_part2_matches_enumeration(seed: int) -> None:
    """The search agrees with enumeration and only adds to part 1."""
    board = _circuit_board(seed)
    total = solve.part2(board)
    assert total == solve.brute2(board)
    assert int(total) >= int(solve.part1(board))


@settings(max_examples=SLOW_EXAMPLES, deadline=None)
@given(SEEDS)
def test_part2_yields_a_circuit(seed: int) -> None:
    """Every trace cell is filled by one of the circuits."""
    board = _circuit_board(seed)
    shapes = circuit_shapes(board)
    trace_cells = (cell for cell in board.cells() if board.tile(cell) != "#")
    assert set(shapes) == set(trace_cells)
    assert shapes in circuit_solutions(board, 2)


@settings(max_examples=BOARD_EXAMPLES, deadline=None)
@given(SEEDS)
def test_given_traces_are_kept(seed: int) -> None:
    """Neither part changes a given trace."""
    board = _circuit_board(seed)
    traces = _given_traces(board).items()
    assert traces <= deduced_shapes(board, propagate(board)).items()
    assert traces <= circuit_shapes(board).items()


@settings(max_examples=FAST_EXAMPLES, deadline=None)
@given(PLACED_SHAPES)
def test_total_ignores_order(shapes: dict[Point, Shape]) -> None:
    """The total is order independent and additive."""
    backwards = dict(reversed(shapes.items()))
    total = total_print_time(shapes)
    assert total_print_time(backwards) == total
    singles = [total_print_time({cell: shape}) for cell, shape in shapes.items()]
    assert total == sum(singles)


@settings(max_examples=FAST_EXAMPLES, deadline=None)
@given(trace_boards())
def test_parse_round_trip(text: str) -> None:
    """Joining the parsed rows gives the text back."""
    assert "\n".join(parse_board(text).tiles) == text


@settings(max_examples=FAST_EXAMPLES, deadline=None)
@given(CELLS, st.sampled_from(Direction.orthogonal()))
def test_link_symmetry(cell: Point, side: Direction) -> None:
    """A link is the same seen from either cell, and sorted."""
    link = link_of(cell, side)
    opposite = Direction(negated(side.offset))
    assert link == link_of(side.step(cell), opposite)
    assert link[0] < link[1]
