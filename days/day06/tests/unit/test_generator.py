"""Unit tests of the random manual generator."""

import random

import pytest

from days.day06.solution.panel import generator
from days.day06.solution.panel.orientation import orientations
from days.day06.solution.panel.wiring import parse_wiring
from days.day06.tests.grids import LIGHTS, REAL_QUERY, SIDE, SQUARE_WIRING

pytestmark = pytest.mark.unit

WIRE_COUNT = 12
LABEL_TRIES = 20
LABEL_SEEDS = range(LABEL_TRIES)
MOVE_SEEDS = range(10)
LARGEST_SHIFT = 50
SHIFT_RANGE = range(-LARGEST_SHIFT, LARGEST_SHIFT + 1)
REQUIRED = frozenset((1, 2, 3, REAL_QUERY))
SMALL_WIRES = (
    (1, 2),
    (1, 3),
    (2, 4),
    (3, 4),
)


def test_grid_wires_list_orthogonal_wires() -> None:
    """Wires follow the rows and columns."""
    assert generator.grid_wires([1, 2, 3, 4], 2) == list(SMALL_WIRES)
    assert len(generator.grid_wires(list(LIGHTS), SIDE)) == WIRE_COUNT


def test_group_by_head_keeps_every_wire() -> None:
    """Orienting wires loses none."""
    wires = generator.grid_wires(list(LIGHTS), SIDE)
    grouped = generator.group_by_head(random.Random(0), wires)
    oriented = [(head, target) for head, targets in grouped.items() for target in targets]
    assert {frozenset(pair) for pair in oriented} == {frozenset(wire) for wire in wires}
    assert len(oriented) == WIRE_COUNT


def test_line_formats() -> None:
    """Both line kinds format."""
    assert generator.format_line(5, [2, 4]) == "5-2,4"
    assert generator.mark_line(7, "?") == "7@?"


def test_wiring_lines_parse_back() -> None:
    """Scrambled lines describe the square."""
    rows = generator.wiring_lines(random.Random(1), list(LIGHTS), SIDE)
    assert parse_wiring("\n".join(rows)) == SQUARE_WIRING


def test_offset_from_subtracts() -> None:
    """The offset is a difference."""
    assert generator.offset_from((1, 1), (3, 0)) == (2, -1)


def test_collinear_detects_lines() -> None:
    """A diagonal is a line, a bent triple is not."""
    assert generator.collinear((0, 0), (1, 1), (2, 2))
    assert not generator.collinear((0, 0), (0, 1), (1, 0))


def test_anchor_cells_follow_labels() -> None:
    """Anchor cells are row-major positions."""
    labels = [LIGHTS[-1], *LIGHTS[:-1]]
    cells = generator.anchor_cells(labels, SIDE)
    assert cells == [(0, 1), (0, 2), (1, 0)]


@pytest.mark.parametrize("seed", LABEL_SEEDS)
def test_random_labels_are_usable(seed: int) -> None:
    """Labels are distinct, complete and not collinear."""
    labels = generator.random_labels(random.Random(seed), SIDE)
    assert len(labels) == len(LIGHTS)
    assert len(set(labels)) == len(LIGHTS)
    assert set(labels) >= REQUIRED
    cells = generator.anchor_cells(labels, SIDE)
    assert not generator.collinear(*cells)


@pytest.mark.parametrize("seed", MOVE_SEEDS)
def test_random_move_stays_in_range(seed: int) -> None:
    """Moves use a known orientation and a bounded shift."""
    move = generator.random_move(random.Random(seed))
    assert move.orientation in orientations()
    assert all(component in SHIFT_RANGE for component in move.shift)


def test_anchor_lines_list_anchors_then_query() -> None:
    """Three anchors precede the query."""
    labels = [1, 2, 3, 4, REAL_QUERY, 5, 6, 7, 8]
    rows = generator.anchor_lines(random.Random(0), labels, SIDE)
    assert len(rows) == 4
    assert rows[-1] == "2026@?"
    heads = [row.partition("@")[0] for row in rows[:SIDE]]
    assert heads == ["1", "2", "3"]
