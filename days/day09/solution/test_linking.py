"""Tests for link propagation."""

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.linking import (
    deduced_shapes,
    forced_links,
    link_of,
    links_around,
    propagate,
    starting_links,
)
from days.day09.solution.traces.shapes import Shape
from lib.grid import Direction

pytestmark = pytest.mark.unit


def test_forced_links_connects_undecided_sides() -> None:
    """With two sides off the other two are connected."""
    around = links_around((0, 0))
    links = {around[Direction.NORTH]: False, around[Direction.WEST]: False}
    forced = forced_links(links, (0, 0))
    forced_sides = (Direction.EAST, Direction.SOUTH)
    assert forced == {around[side]: True for side in forced_sides}


def test_forced_links_is_empty_while_undetermined() -> None:
    """Nothing is forced on an untouched cell."""
    assert forced_links({}, (0, 0)) == {}


def test_link_of_is_the_same_from_both_cells() -> None:
    """Both neighbours name one link."""
    assert link_of((0, 0), Direction.EAST) == link_of((0, 1), Direction.WEST)


def test_propagate_deduces_a_circuit() -> None:
    """A 2x2 damaged board is forced."""
    board = parse_board("..\n..")
    shapes = deduced_shapes(board, propagate(board))
    assert shapes == {
        (0, 0): Shape.SOUTH_EAST,
        (0, 1): Shape.SOUTH_WEST,
        (1, 0): Shape.NORTH_EAST,
        (1, 1): Shape.NORTH_WEST,
    }


def test_starting_links_rejects_disagreeing_tiles() -> None:
    """Given traces must agree."""
    with pytest.raises(ValueError, match="disagree"):
        starting_links(parse_board("-|"))


def test_propagate_rejects_impossible_cell() -> None:
    """A dead end fits no shape."""
    with pytest.raises(ValueError, match="no shape fits"):
        propagate(parse_board(".#"))
