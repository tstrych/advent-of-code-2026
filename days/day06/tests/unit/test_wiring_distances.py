"""Unit tests of the wiring parser and the wire-distance reasoning."""

import pytest

from days.day06.solution.panel.distances import centre_light, distances_from, find_corners, is_corner
from days.day06.solution.panel.wiring import parse_line, parse_wiring
from days.day06.tests.grids import CENTRE, CORNERS, PATH, RING, SQUARE, SQUARE_WIRING

pytestmark = pytest.mark.unit

STAR = (
    (1, frozenset((2, 3))),
    (2, frozenset((1,))),
    (3, frozenset((1,))),
)
PAIRS = (
    (1, frozenset((2,))),
    (2, frozenset((1,))),
    (3, frozenset((4,))),
    (4, frozenset((3,))),
)


def test_parse_line_splits_head_and_targets() -> None:
    """A line gives its head and targets."""
    assert parse_line("5-2,4") == (5, [2, 4])


def test_parse_line_rejects_missing_separator() -> None:
    """A line without a dash is malformed."""
    with pytest.raises(ValueError, match="malformed line '12'"):
        parse_line("12")


def test_parse_wiring_is_undirected() -> None:
    """Targets point back to their head."""
    assert parse_wiring("1-2,3\n") == dict(STAR)


def test_parse_wiring_merges_both_ends() -> None:
    """A wire listed from both ends is one wire."""
    assert parse_wiring("1-2\n2-1\n") == dict(PAIRS[:2])


def test_parse_wiring_keeps_lights_without_a_line() -> None:
    """Lights that never head a line are still nodes."""
    assert parse_wiring(SQUARE) == SQUARE_WIRING


def test_distances_along_a_path() -> None:
    """Distances count wires."""
    assert distances_from(parse_wiring(PATH), 1) == {1: 0, 2: 1, 3: 2}


def test_distances_skip_other_components() -> None:
    """Unreachable lights are absent."""
    assert distances_from(dict(PAIRS), 1) == {1: 0, 2: 1}


def test_is_corner_checks_degree() -> None:
    """Only lights with two wires are corners."""
    predicate = is_corner(SQUARE_WIRING)
    assert predicate(1)
    assert not predicate(CENTRE)


def test_find_corners_of_square() -> None:
    """The four corners come sorted."""
    assert find_corners(SQUARE_WIRING) == CORNERS


def test_find_corners_rejects_path() -> None:
    """A path has only one such light."""
    with pytest.raises(ValueError, match="found 1 corners, expected 4"):
        find_corners(parse_wiring(PATH))


def test_centre_light_of_square() -> None:
    """The middle of the square is 5."""
    assert centre_light(SQUARE_WIRING) == CENTRE


def test_centre_light_rejects_even_grid() -> None:
    """A two by two grid has no middle."""
    with pytest.raises(ValueError, match=r"expected exactly one centre light, found \[\]"):
        centre_light(parse_wiring(RING))
