"""Tests for the wiring parser."""

import pytest

from days.day06.solution.panel.wiring import parse_wiring

pytestmark = pytest.mark.unit


def test_wires_are_undirected() -> None:
    """A listed wire is wired from both ends."""
    wiring = parse_wiring("1-2,3\n")
    assert wiring[1] == {2, 3}
    assert wiring[2] == {1}
    assert wiring[3] == {1}


def test_light_only_on_the_right_is_a_node() -> None:
    """A light never heading a line still exists."""
    assert 9 in parse_wiring("4-9\n")


def test_wire_listed_from_both_ends_is_merged() -> None:
    """Listing a wire twice does not duplicate it."""
    wiring = parse_wiring("1-2\n2-1\n")
    assert len(wiring) == 2
    assert wiring[1] == {2}


def test_malformed_line_raises() -> None:
    """A line without a dash is rejected."""
    with pytest.raises(ValueError, match="malformed line"):
        parse_wiring("12\n")
