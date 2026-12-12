"""Unit cases for the forward passes."""

from collections.abc import Mapping

import pytest

from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Location,
    Midpoint,
    Offset,
    Position,
    parse_instructions,
)
from days.day07.solution.locations.locating import is_ready, locate_all, position_of
from days.day07.tests.instructions_text import EXAMPLE1, EXAMPLE1_KNOWN, known_positions, position_at

pytestmark = pytest.mark.unit

ZERO_PAIR = "0,0"
ORIGIN = position_at(ZERO_PAIR)
OFFSET = Offset(location="B", anchor="A", step=position_at("1,1"))
LONG_OFFSET = Offset(location="B", anchor="A", step=position_at("17,-161"))
MIDPOINT = Midpoint(location="Z", first="P", second="Q")


@pytest.mark.parametrize(
    ("instruction", "known", "expected"),
    [
        (Fixed(location="A", position=ORIGIN), {}, True),
        (OFFSET, {}, False),
        (OFFSET, known_positions(A=ZERO_PAIR), True),
        (MIDPOINT, known_positions(P=ZERO_PAIR), False),
        (MIDPOINT, known_positions(P=ZERO_PAIR, Q=ZERO_PAIR), True),
    ],
)
def test_is_ready(instruction: Instruction, known: Mapping[Location, Position], *, expected: bool) -> None:
    """Ready means every dependency is known."""
    assert is_ready(instruction, known) is expected


@pytest.mark.parametrize(
    ("instruction", "known", "expected"),
    [
        (Fixed(location="A", position=position_at("3,4")), {}, "3,4"),
        (LONG_OFFSET, known_positions(A="10606,13707"), "10623,13546"),
        (
            Midpoint(location="D", first="E", second="B"),
            known_positions(E="10379,13888", B="10623,13546"),
            "10501,13717",
        ),
        (MIDPOINT, known_positions(P="-3,0", Q="1,-4"), "-1,-2"),
    ],
)
def test_position_of(instruction: Instruction, known: Mapping[Location, Position], expected: str) -> None:
    """Each kind computes its position."""
    assert position_of(instruction, known) == position_at(expected)


@pytest.mark.parametrize(
    ("end", "message"),
    [
        ("1,0", "midpoint of Z is not integral: 1,0"),
        ("2,1", "is not integral: 2,1"),
    ],
)
def test_position_of_odd_midpoint(end: str, message: str) -> None:
    """A midpoint off the integer lattice raises."""
    known = known_positions(P="0,0", Q=end)
    with pytest.raises(ValueError, match=message):
        position_of(MIDPOINT, known)


def test_locate_all_example() -> None:
    """Dangling names never become ready."""
    assert locate_all(parse_instructions(EXAMPLE1)) == EXAMPLE1_KNOWN


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("B is +1,+0 from A\nA is at 0,0", known_positions(A="0,0", B="1,0")),
        ("A is +5,+5 from U\nA is at 1,1\nA is at 9,9", known_positions(A="1,1")),
        ("", {}),
    ],
)
def test_locate_all(text: str, expected: Mapping[Location, Position]) -> None:
    """Order does not matter and the first usable instruction wins."""
    assert locate_all(parse_instructions(text)) == expected
