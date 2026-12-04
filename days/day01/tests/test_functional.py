"""Functional tests for day 01: text in, answer out."""

import pytest

from days.day01.solution import solve

pytestmark = pytest.mark.functional

SHARED_PRODUCT = 30
LEAST_PRODUCT = 105
IDS_MOST_PRODUCT = 8000
IDS_LEAST_PRODUCT = 6000


def test_only_three_distinct_ids() -> None:
    """With three distinct IDs both parts pick the same set."""
    puzzle = solve.parse("2\n2\n2\n3\n3\n5\n")
    assert solve.part1(puzzle) == SHARED_PRODUCT
    assert solve.part2(puzzle) == SHARED_PRODUCT


def test_most_and_least_frequent() -> None:
    """Each part picks its own end of the ranking."""
    puzzle = solve.parse("2\n2\n2\n2\n3\n3\n3\n5\n5\n7\n")
    assert solve.part1(puzzle) == SHARED_PRODUCT
    assert solve.part2(puzzle) == LEAST_PRODUCT


def test_multiplies_ids_not_counts() -> None:
    """The product is over IDs rather than their counts."""
    puzzle = solve.parse("10\n10\n10\n20\n20\n30\n40\n40\n40\n40\n")
    assert solve.part1(puzzle) == IDS_MOST_PRODUCT
    assert solve.part2(puzzle) == IDS_LEAST_PRODUCT


def test_input_order_does_not_matter() -> None:
    """Interleaved IDs are counted correctly."""
    puzzle = solve.parse("7\n5\n7\n3\n7\n5\n")
    assert solve.part1(puzzle) == LEAST_PRODUCT
    assert solve.part2(puzzle) == LEAST_PRODUCT


def test_part1_needs_three_distinct() -> None:
    """Part 1 raises with two distinct IDs."""
    puzzle = solve.parse("1\n1\n2\n")
    with pytest.raises(ValueError, match="2 distinct"):
        solve.part1(puzzle)


def test_part2_needs_three_distinct() -> None:
    """Part 2 raises with one distinct ID."""
    puzzle = solve.parse("9\n")
    with pytest.raises(ValueError, match="1 distinct"):
        solve.part2(puzzle)
