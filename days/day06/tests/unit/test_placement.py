"""Unit tests of the anchor block parser."""

import pytest

from days.day06.solution.panel.placement import (
    Placement,
    default_placement,
    format_point,
    parse_placement,
    parse_point,
    split_mark,
)
from days.day06.tests.grids import REAL_QUERY

pytestmark = pytest.mark.unit

REAL_ANCHORS = (
    (1, (47, 30)),
    (2, (29, 59)),
    (3, (56, 35)),
)
EXAMPLE_ANCHORS = (
    (1, (11, 20)),
    (2, (10, 22)),
    (3, (12, 20)),
)


def test_default_placement_is_the_real_one() -> None:
    """The defaults match the real puzzle."""
    assert default_placement() == Placement(anchors=REAL_ANCHORS, query=REAL_QUERY)


def test_split_mark_separates_light_and_mark() -> None:
    """Both query and anchor lines split."""
    assert split_mark("7@?") == (7, "?")
    assert split_mark("7@11,20") == (7, "11,20")


def test_split_mark_rejects_missing_separator() -> None:
    """A line without the mark is malformed."""
    with pytest.raises(ValueError, match="malformed line '7'"):
        split_mark("7")


def test_parse_point_reads_signed_numbers() -> None:
    """Points may be negative."""
    assert parse_point("11,20") == (11, 20)
    assert parse_point("-3,4") == (-3, 4)


def test_parse_point_rejects_three_values() -> None:
    """A point has two coordinates."""
    with pytest.raises(ValueError, match="too many values"):
        parse_point("1,2,3")


def test_format_point_joins_with_comma() -> None:
    """Points print as x,y."""
    assert format_point((12, 22)) == "12,22"
    assert format_point((-1, 0)) == "-1,0"


def test_parse_placement_reads_anchors_and_query() -> None:
    """The example block parses."""
    parsed = parse_placement("1@11,20\n2@10,22\n3@12,20\n7@?\n")
    assert parsed == Placement(anchors=EXAMPLE_ANCHORS, query=7)


def test_parse_placement_rejects_two_queries() -> None:
    """Only one query is allowed."""
    with pytest.raises(ValueError, match="bad block"):
        parse_placement("1@0,0\n2@0,1\n3@1,0\n7@?\n8@?")


def test_parse_placement_rejects_two_anchors() -> None:
    """Three anchors are required."""
    with pytest.raises(ValueError, match="expected 3 anchors and 1 query"):
        parse_placement("1@0,0\n2@0,1\n7@?")
