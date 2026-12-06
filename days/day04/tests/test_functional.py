"""Functional tests of parse and both parts on literal inputs."""

import pytest

from days.day04.solution import solve

pytestmark = pytest.mark.functional


@pytest.mark.parametrize(("text", "expected"), [("r\n", 1), ("rv\n??\nrgr\n", 5)])
def test_part1_sums_periods(text: str, expected: int) -> None:
    """Part 1 adds the shortest period of every line."""
    assert solve.part1(solve.parse(text)) == expected


@pytest.mark.parametrize("text", ["rv\nrv\n", "r?\n?v\n"])
def test_part2_joins_lines(text: str) -> None:
    """Part 2 finds the period of all lines joined together."""
    assert solve.part2(solve.parse(text)) == 2


def test_part1_rejects_blank_inner_line() -> None:
    """A blank line inside the input is an empty barcode."""
    puzzle = solve.parse("rv\n\nrr\n")
    with pytest.raises(ValueError, match="no period fits"):
        solve.part1(puzzle)


def test_parse_drops_trailing_blank_lines() -> None:
    """Trailing blank lines vanish and lines are kept as they are."""
    assert solve.parse("ab\ncd\n\n") == ["ab", "cd"]
