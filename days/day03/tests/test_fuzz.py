"""Fuzz tests: parsing is total and the parts stay consistent."""

from typing import Final

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day03.solution import solve
from days.day03.solution.constants import GROUND, TREE

pytestmark = pytest.mark.fuzz

EXAMPLES: Final = 50
MAX_LENGTH: Final = 40


@settings(max_examples=EXAMPLES)
@given(st.text(max_size=MAX_LENGTH))
def test_parse_never_raises(text: str) -> None:
    """Any text becomes exactly the positions of its tree characters."""
    trees = solve.parse(text)
    assert isinstance(trees, frozenset)
    for row, col in trees:
        assert isinstance(row, int)
        assert isinstance(col, int)
        assert min(row, col) >= 0
    assert trees == expected_trees(text)


def expected_trees(text: str) -> set[tuple[int, int]]:
    """Scan the text cell by cell for tree characters."""
    lines = text.strip("\n").split("\n")
    found: set[tuple[int, int]] = set()
    for row, line in enumerate(lines):
        cols = (col for col, char in enumerate(line) if char == TREE)
        found.update((row, col) for col in cols)
    return found


@settings(max_examples=EXAMPLES)
@given(st.text(alphabet=f"{TREE}{GROUND}\n", max_size=MAX_LENGTH))
def test_parts_are_consistent(text: str) -> None:
    """Counts are non-negative and rotation only adds squares."""
    puzzle = solve.parse(text)
    axis = solve.part1(puzzle)
    rotated = solve.part2(puzzle)
    assert isinstance(axis, int)
    assert isinstance(rotated, int)
    assert 0 <= axis <= rotated
