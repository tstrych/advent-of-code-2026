"""Functional tests: text in, both answers out."""

import pytest

from days.day02.solution import solve

pytestmark = pytest.mark.functional


@pytest.mark.parametrize(
    ("text", "first", "second"),
    [
        ("r\n", 6, 6),
        ("o", 1, 1),
        ("rv", 11, 11),
        ("vr", 6, 11),
        ("ob", 4, 7),
        ("yo", 7, 7),
        ("gg", 9, 9),
        ("\n", 0, 0),
        ("  ob \n", 4, 7),
    ],
)
def test_both_parts(text: str, first: int, second: int) -> None:
    """Hand computed answers for tiny programs."""
    puzzle = solve.parse(text)
    assert solve.part1(puzzle) == first
    assert solve.part2(puzzle) == second
