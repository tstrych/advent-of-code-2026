"""Tests for the part 1 link rules."""

import pytest

from days.day09.solution.traces.board import parse_board
from days.day09.solution.traces.linking import (
    Link,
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

CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"
SQUARE_TEXT = "..\n.."
STRIP_TEXT = "....\n...."

ORIGIN = (0, 0)
NORTH_LINK = ((-1, 0), (0, 0))
EAST_LINK = ((0, 0), (0, 1))
SOUTH_LINK = ((0, 0), (1, 0))
WEST_LINK = ((0, -1), (0, 0))

GIVEN_SQUARE_LINKS = 12
EDGE_LINKS = 8
CIRCUIT_LINKS = 4
type Decisions = dict[Link, bool]

FORCING_CASES: tuple[tuple[Decisions, Decisions], ...] = (
    ({}, {}),
    ({NORTH_LINK: False, WEST_LINK: False}, {EAST_LINK: True, SOUTH_LINK: True}),
    ({EAST_LINK: True, SOUTH_LINK: True}, {NORTH_LINK: False, WEST_LINK: False}),
    ({NORTH_LINK: True, EAST_LINK: False, SOUTH_LINK: True, WEST_LINK: False}, {}),
)
UNFIT_CASES = (
    {NORTH_LINK: True, EAST_LINK: True, SOUTH_LINK: True},
    {NORTH_LINK: False, EAST_LINK: False, WEST_LINK: False},
)
STRIP_CORNERS = (
    ((0, 0), Shape.SOUTH_EAST),
    ((0, 3), Shape.SOUTH_WEST),
    ((1, 0), Shape.NORTH_EAST),
    ((1, 3), Shape.NORTH_WEST),
)


def test_link_of_is_canonical() -> None:
    """Both cells of a boundary name the same link."""
    inner = (1, 1)
    assert link_of(inner, Direction.NORTH) == ((0, 1), inner)
    assert link_of(inner, Direction.SOUTH) == (inner, (2, 1))
    assert link_of(ORIGIN, Direction.WEST) == WEST_LINK
    assert link_of(ORIGIN, Direction.EAST) == link_of((0, 1), Direction.WEST)


def test_links_around_covers_the_four_sides() -> None:
    """Every orthogonal side has a link."""
    around = links_around(ORIGIN)
    assert set(around) == set(Direction.orthogonal())
    assert around[Direction.EAST] == EAST_LINK


def test_starting_links_of_given_traces() -> None:
    """Given traces connect the inner links."""
    links = starting_links(parse_board("F7\nLJ"))
    assert len(links) == GIVEN_SQUARE_LINKS
    assert sum(links.values()) == CIRCUIT_LINKS


def test_starting_links_of_damaged_cells() -> None:
    """Damaged cells only get edge links."""
    links = starting_links(parse_board(SQUARE_TEXT))
    assert len(links) == EDGE_LINKS
    assert not any(links.values())


def test_disagreeing_tiles_are_rejected() -> None:
    """A trace pointing into an obstruction is a contradiction."""
    board = parse_board("F#")
    with pytest.raises(ValueError, match="tiles disagree about link"):
        starting_links(board)


@pytest.mark.parametrize(("known", "forced"), FORCING_CASES)
def test_forced_links(known: dict[Link, bool], forced: dict[Link, bool]) -> None:
    """The two-sides rule decides the undecided links or nothing."""
    assert forced_links(known, ORIGIN) == forced


@pytest.mark.parametrize("known", UNFIT_CASES)
def test_unfit_sides_are_rejected(known: dict[Link, bool]) -> None:
    """Too many or too few connected sides fit no shape."""
    with pytest.raises(ValueError, match=r"no shape fits damaged cell \(0, 0\)"):
        forced_links(known, ORIGIN)


def test_propagate_decides_the_square() -> None:
    """The 2x2 board is fully decided."""
    links = propagate(parse_board(SQUARE_TEXT))
    assert len(links) == GIVEN_SQUARE_LINKS
    assert sum(links.values()) == CIRCUIT_LINKS


def test_deduced_shapes_skip_undecided_cells() -> None:
    """Only the corners of the strip are known."""
    board = parse_board(STRIP_TEXT)
    assert deduced_shapes(board, propagate(board)) == dict(STRIP_CORNERS)


def test_deduced_shapes_omit_obstructions() -> None:
    """Obstructions have no shape."""
    board = parse_board(CIRCUIT_BOARD_TEXT)
    shapes = deduced_shapes(board, propagate(board))
    assert len(shapes) == EDGE_LINKS
    assert (1, 1) not in shapes
