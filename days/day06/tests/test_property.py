"""Property tests over random scrambled grids."""

import random
from collections import Counter
from collections.abc import Iterator
from math import isqrt

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day06.solution import solve
from days.day06.solution.panel.orientation import Cell, Orientation, grid_layout, orientations
from days.day06.solution.panel.placement import Point, format_point, parse_point
from days.day06.solution.panel.wiring import Wiring, parse_wiring
from days.day06.tests.grids import CENTRE, SQUARE, SQUARE_WIRING
from lib.parsing import lines

pytestmark = pytest.mark.property

FEW = 20
MEDIUM = 30
MANY = 50
LARGEST_SEED = 4294967295
FAR = 1000000
NEAR = 100
SEEDS = st.integers(0, LARGEST_SEED)
COORDINATES = st.integers(-FAR, FAR)
POINTS = st.tuples(COORDINATES, COORDINATES)
OFFSETS = st.integers(-NEAR, NEAR)
CELLS = st.tuples(OFFSETS, OFFSETS)
MANUAL_LINES = st.permutations(lines(SQUARE))
TURNS = st.sampled_from(orientations())


def generated(seed: int) -> solve.Puzzle:
    """The parsed random puzzle of a seed."""
    return solve.parse(solve.gen(random.Random(seed)))


def manhattan(first: Cell, second: Cell) -> int:
    """Grid distance between two cells."""
    pairs = zip(first, second, strict=True)
    return sum(abs(here - there) for here, there in pairs)


def wire_ends(wiring: Wiring) -> Iterator[tuple[int, int]]:
    """Every wire seen from each of its ends."""
    for light, linked in wiring.items():
        yield from ((light, other) for other in linked)


def shuffled_line(line: str, rng: random.Random) -> str:
    """The manual line with its targets reordered."""
    head, _, tail = line.partition("-")
    targets = tail.split(",")
    rng.shuffle(targets)
    return "-".join((head, ",".join(targets)))


@settings(max_examples=MEDIUM)
@given(SEEDS)
def test_parts_agree_with_brute_force(seed: int) -> None:
    """Fast and brute solutions match."""
    puzzle = generated(seed)
    assert solve.part1(puzzle) == solve.brute1(puzzle)
    assert solve.part2(puzzle) == solve.brute2(puzzle)


@settings(max_examples=MEDIUM)
@given(SEEDS)
def test_wiring_is_a_symmetric_grid(seed: int) -> None:
    """Wires go both ways and degrees fit a square grid."""
    wiring = generated(seed).wiring
    assert all(light in wiring[other] for light, other in wire_ends(wiring))
    inner = isqrt(len(wiring)) - 2
    degrees = Counter(len(linked) for linked in wiring.values())
    assert degrees == {2: 4, 3: 4 * inner, 4: inner * inner}


@settings(max_examples=MEDIUM)
@given(MANUAL_LINES, st.randoms())
def test_line_order_does_not_matter(manual_lines: list[str], rng: random.Random) -> None:
    """Reordering lines and targets changes nothing."""
    manual = "\n".join(shuffled_line(line, rng) for line in manual_lines)
    assert parse_wiring(manual) == SQUARE_WIRING
    assert solve.part1(solve.parse(manual)) == CENTRE


@settings(max_examples=MANY)
@given(POINTS)
def test_point_round_trip(point: Point) -> None:
    """Formatting and parsing are inverse."""
    assert parse_point(format_point(point)) == point


@settings(max_examples=MANY)
@given(TURNS, CELLS, CELLS)
def test_orientation_is_an_isometry(turn: Orientation, first: Cell, second: Cell) -> None:
    """Distances survive every orientation."""
    turned = manhattan(turn.apply(first), turn.apply(second))
    assert turned == manhattan(first, second)


@settings(max_examples=FEW)
@given(SEEDS)
def test_layout_is_a_grid(seed: int) -> None:
    """Lights fill the square and wires join neighbours."""
    wiring = generated(seed).wiring
    layout = grid_layout(wiring)
    side = isqrt(len(wiring))
    assert set(layout) == set(wiring)
    square = [divmod(index, side) for index in range(len(wiring))]
    assert sorted(layout.values()) == square
    wires = tuple(wire_ends(wiring))
    steps = {manhattan(layout[light], layout[other]) for light, other in wires}
    assert steps == {1}
