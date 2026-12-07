"""Functional tests of parse and both parts on literal manuals."""

import pytest

from days.day06.solution import solve
from days.day06.solution.panel.placement import default_placement
from days.day06.tests.grids import CENTRE, PATH, RING, SQUARE

pytestmark = pytest.mark.functional


def test_part1_square() -> None:
    """The centre of the square is 5."""
    assert solve.part1(solve.parse(SQUARE)) == CENTRE


@pytest.mark.parametrize(
    ("marks", "answer"),
    [
        ("1@0,0\n3@2,0\n7@0,2\n9@?\n", "2,2"),
        ("1@10,20\n3@10,22\n7@12,20\n9@?\n", "12,22"),
        ("1@0,0\n3@0,-2\n7@-2,0\n5@?\n", "-1,-1"),
    ],
)
def test_part2_orientations(marks: str, answer: str) -> None:
    """Swaps, shifts and flips are all handled."""
    assert solve.part2(solve.parse(f"{SQUARE}\n{marks}")) == answer


def test_part1_rejects_path() -> None:
    """A path is not a grid."""
    with pytest.raises(ValueError, match="found 1 corners"):
        solve.part1(solve.parse(PATH))


def test_part1_rejects_even_grid() -> None:
    """An even grid has no centre."""
    with pytest.raises(ValueError, match="expected exactly one centre light"):
        solve.part1(solve.parse(RING))


def test_part2_rejects_collinear_anchors() -> None:
    """Collinear anchors are ambiguous."""
    puzzle = solve.parse(f"{SQUARE}\n1@0,0\n2@0,1\n3@0,2\n9@?\n")
    with pytest.raises(ValueError, match="orientations fit"):
        solve.part2(puzzle)


def test_part2_rejects_unknown_query() -> None:
    """The query must be in the grid."""
    puzzle = solve.parse(f"{SQUARE}\n1@0,0\n3@2,0\n7@0,2\n42@?\n")
    with pytest.raises(ValueError, match="light 42 not in the grid"):
        solve.part2(puzzle)


def test_parse_rejects_extra_blocks() -> None:
    """At most two blocks are allowed."""
    with pytest.raises(ValueError, match="found 1 extra blocks"):
        solve.parse(f"{SQUARE}\n1@0,0\n3@2,0\n7@0,2\n9@?\n\n1@0,0\n")


def test_parse_single_block_uses_defaults() -> None:
    """Without a second block the real anchors apply."""
    assert solve.parse(SQUARE).placement == default_placement()
