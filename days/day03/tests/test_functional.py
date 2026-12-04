"""Functional tests from text to answers on hand-checked maps."""

import random

import pytest

from days.day03.solution import solve

pytestmark = pytest.mark.functional


@pytest.mark.parametrize(
    ("text", "axis", "rotated"),
    [
        ("#\n", 0, 0),
        ("...\n...\n", 0, 0),
        ("##\n##\n", 1, 1),
        (".#.\n#.#\n.#.\n", 0, 1),
        ("###\n###\n###\n", 5, 6),
        ("##\n#.\n", 0, 0),
    ],
)
def test_both_parts(text: str, axis: int, rotated: int) -> None:
    """Both parts and the reference agree with the hand count."""
    puzzle = solve.parse(text)
    assert solve.part1(puzzle) == axis
    assert solve.part2(puzzle) == rotated
    assert solve.brute2(puzzle) == rotated


def test_generated_map_agrees_with_reference() -> None:
    """A generated map parses and both methods agree on it."""
    text = solve.gen(random.Random(1))
    assert isinstance(text, str)
    puzzle = solve.parse(text)
    assert solve.part2(puzzle) == solve.brute2(puzzle)
