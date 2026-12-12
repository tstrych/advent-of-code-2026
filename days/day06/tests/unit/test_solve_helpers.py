"""Unit tests of the helpers in the day's entry point."""

import random

import pytest

from days.day06.solution import solve
from days.day06.solution.panel.distances import find_corners
from days.day06.solution.panel.placement import Manual, Placement
from days.day06.tests.grids import CENTRE, SQUARE, SQUARE_WIRING

pytestmark = pytest.mark.unit

SHIFTED_ANCHORS = (
    (1, (10, 20)),
    (3, (10, 22)),
    (7, (12, 20)),
)
COLLINEAR_ANCHORS = (
    (1, (0, 0)),
    (2, (0, 1)),
    (3, (0, 2)),
)


def test_eccentricity_of_corner_and_centre() -> None:
    """The centre is closer to everything."""
    puzzle = solve.parse(SQUARE)
    assert solve.eccentricity(puzzle, 1) == 4
    assert solve.eccentricity(puzzle, CENTRE) == 2


def test_brute1_finds_centre() -> None:
    """The brute force agrees on the square."""
    assert solve.brute1(solve.parse(SQUARE)) == CENTRE


def test_shifted_queries_from_one_corner() -> None:
    """Only the translating layout contributes."""
    puzzle = Manual(wiring=SQUARE_WIRING, placement=Placement(anchors=SHIFTED_ANCHORS, query=9))
    assert solve.shifted_queries(puzzle, 1) == {(12, 22)}


def test_brute2_rejects_ambiguous_anchors() -> None:
    """Collinear anchors give two points."""
    puzzle = Manual(wiring=SQUARE_WIRING, placement=Placement(anchors=COLLINEAR_ANCHORS, query=9))
    with pytest.raises(ValueError, match="matching layouts give"):
        solve.brute2(puzzle)


def test_gen_produces_a_grid_manual() -> None:
    """The generated text parses to a grid."""
    puzzle = solve.parse(solve.gen(random.Random(0)))
    assert isinstance(puzzle, Manual)
    assert len(find_corners(puzzle.wiring)) == 4
