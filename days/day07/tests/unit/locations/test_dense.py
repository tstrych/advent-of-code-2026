"""Tests for the dense least-squares reference."""

import pytest

from days.day07.solution.locations.dense import locate_by_least_squares
from days.day07.solution.locations.instructions import format_position, parse_instructions
from days.day07.tests.instructions_text import BARREL_ANSWER, GADGET

pytestmark = pytest.mark.unit


def test_least_squares_locates_the_barrel() -> None:
    """The barrel is fixed by the instructions together."""
    position = locate_by_least_squares(parse_instructions(GADGET), "X")
    assert format_position(position) == BARREL_ANSWER


def test_least_squares_rejects_undetermined() -> None:
    """A location nothing fixes is an error."""
    with pytest.raises(LookupError, match="Q is not determined"):
        locate_by_least_squares(parse_instructions(GADGET), "Q")


def test_least_squares_rejects_contradiction() -> None:
    """Inconsistent instructions are an error."""
    instructions = parse_instructions("A is at 1,1\nA is at 2,2")
    with pytest.raises(ValueError, match="contradict"):
        locate_by_least_squares(instructions, "A")
