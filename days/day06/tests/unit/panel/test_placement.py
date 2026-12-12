"""Tests for parsing the anchor and query block."""

import pytest

from days.day06.solution.constants import DEFAULT_QUERY
from days.day06.solution.panel.placement import Placement, default_placement, parse_placement

pytestmark = pytest.mark.unit

BLOCK = "1@11,20\n2@10,22\n3@12,-20\n7@?"
ANCHORS = (
    (1, (11, 20)),
    (2, (10, 22)),
    (3, (12, -20)),
)


def test_parse_placement() -> None:
    """Anchors and the query are read from the block."""
    expected = Placement(anchors=ANCHORS, query=7)
    assert parse_placement(BLOCK) == expected


def test_default_placement() -> None:
    """The real input's anchors and query."""
    placement = default_placement()
    first = (1, (47, 30))
    assert placement.anchors[0] == first
    assert placement.query == DEFAULT_QUERY


def test_line_without_mark_raises() -> None:
    """A line without `@` is named in the error."""
    with pytest.raises(ValueError, match="oops"):
        parse_placement("oops")


@pytest.mark.parametrize("block", ["1@1,1\n2@2,2\n3@3,4", "1@1,1\n2@2,2\n7@?"])
def test_wrong_counts_raise(block: str) -> None:
    """Exactly three anchors and one query are required."""
    with pytest.raises(ValueError, match="expected"):
        parse_placement(block)
