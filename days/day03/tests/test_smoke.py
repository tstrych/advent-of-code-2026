"""Smoke tests: the day imports and parses."""

from typing import Final

import pytest

from days.day03.solution import constants, rotated, solve, squares

pytestmark = pytest.mark.smoke

LATTICE: Final = "#.#.#\n.....\n#.#.#\n.....\n#.#.#\n"
LATTICE_TREES: Final = 9


def test_modules_and_entry_points_exist() -> None:
    """All modules import and the entry points are callable."""
    assert constants.TREE
    entry_points = (
        rotated.count_rotated_squares,
        squares.count_squares,
        solve.parse,
        solve.part1,
        solve.part2,
        solve.brute2,
        solve.gen,
    )
    assert all(callable(entry_point) for entry_point in entry_points)


def test_parse_returns_tree_points() -> None:
    """Parsing gives a frozen set of integer pairs."""
    trees = solve.parse(LATTICE)
    assert isinstance(trees, frozenset)
    assert len(trees) == LATTICE_TREES
    for point in trees:
        assert isinstance(point, tuple)
        assert [type(coordinate) for coordinate in point] == [int, int]
    assert trees >= {(0, 0), (2, 4), (4, 2)}
