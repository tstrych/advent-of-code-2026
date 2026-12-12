"""Unit tests for the day 01 input analysis."""

from typing import Final

import pytest

from days.day01.solution.explore import explore

pytestmark = pytest.mark.unit

ID_STEP: Final = 10
DISTINCT_IDS: Final = 7
SEVEN_IDS_SUMMARY: Final = (
    "distinct ids: 7",
    "top: [(70, 7), (60, 6), (50, 5), (40, 4), (30, 3)]",
    "bottom: [(50, 5), (40, 4), (30, 3), (20, 2), (10, 1)]",
)
TWO_IDS_SUMMARY: Final = ("distinct ids: 2", "top: [(4, 2), (9, 1)]", "bottom: [(4, 2), (9, 1)]")


def repeated_ids_text(distinct: int) -> str:
    """ID 10*k written k times, one per line, for k = 1..distinct."""
    id_lines = (repeated_line(ID_STEP * count, count) for count in range(1, distinct + 1))
    return "".join(id_lines)


def repeated_line(id_value: int, count: int) -> str:
    """One ID line written `count` times."""
    return f"{id_value}\n" * count


def test_summary_lists_counts_and_both_edges() -> None:
    """The distinct total, the five most and the five least frequent (ID, count) pairs, one per line."""
    assert tuple(explore(repeated_ids_text(DISTINCT_IDS)).split("\n")) == SEVEN_IDS_SUMMARY


def test_summary_with_fewer_ids_than_the_edge() -> None:
    """With fewer distinct IDs than the edge size, both edges show every ID."""
    assert tuple(explore("4\n9\n4\n").split("\n")) == TWO_IDS_SUMMARY
