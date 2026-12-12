"""Tests for the fixed point that locates positions."""

import pytest

from days.day07.solution.locations.instructions import Position, parse_instruction, parse_instructions
from days.day07.solution.locations.locating import is_ready, locate_all, position_of

pytestmark = pytest.mark.unit

ORIGIN_ONLY = "A is at 0,0"


@pytest.mark.parametrize(
    ("line", "ready"),
    [
        ("B is at 1,1", True),
        ("B is +1,+1 from A", True),
        ("B is +1,+1 from C", False),
        ("B is between A and C", False),
    ],
)
def test_is_ready_needs_every_dependency(line: str, *, ready: bool) -> None:
    """Every dependency must be known."""
    known = locate_all(parse_instructions(ORIGIN_ONLY))
    assert is_ready(parse_instruction(line), known) is ready


@pytest.mark.parametrize(
    ("line", "expected"),
    [("B is -3,+1 from A", (-1, 5)), ("B is between A and C", (4, 1))],
)
def test_position_of_offset_and_midpoint(line: str, expected: tuple[int, int]) -> None:
    """Offsets add the step and midpoints average the ends."""
    known = locate_all(parse_instructions("A is at 2,4\nC is at 6,-2"))
    assert position_of(parse_instruction(line), known) == expected


def test_position_of_rejects_half_midpoint() -> None:
    """A midpoint off the integer lattice is an error."""
    known = locate_all(parse_instructions("A is at 0,0\nC is at 1,0"))
    with pytest.raises(ValueError, match="1,0"):
        position_of(parse_instruction("B is between A and C"), known)


def test_locate_all_in_any_order() -> None:
    """Later dependencies, duplicates, dangling names and cycles are handled."""
    text = """D is between B and C
B is +1,+1 from Z
B is +2,+0 from A
C is +2,+2 from B
A is at 0,0
E is +0,+0 from F
F is +0,+0 from E"""
    expected = {
        "A": Position(0, 0),
        "B": Position(2, 0),
        "C": Position(4, 2),
        "D": Position(3, 1),
    }
    assert locate_all(parse_instructions(text)) == expected
