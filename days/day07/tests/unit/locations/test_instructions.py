"""Tests for parsing instructions."""

import pytest

from days.day07.solution.locations.instructions import (
    Fixed,
    Midpoint,
    Offset,
    Position,
    dependencies_of,
    format_position,
    parse_instruction,
    parse_instructions,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("line", "dependencies"),
    [
        ("A is at 3,4", ()),
        ("Y is -2,+8 from X", ("X",)),
        ("Z is between X and Y", ("X", "Y")),
    ],
)
def test_dependencies_of(line: str, dependencies: tuple[str, ...]) -> None:
    """Each kind needs its anchor or its two ends."""
    assert dependencies_of(parse_instruction(line)) == dependencies


def test_parse_fixed() -> None:
    """An `at` line gives a fixed instruction."""
    assert parse_instruction("A is at 3,4") == Fixed(location="A", position=Position(3, 4))


def test_parse_offset_with_signs() -> None:
    """Signed steps are read, including minus zero."""
    assert parse_instruction("Y is -2,+8 from X") == Offset(
        location="Y",
        anchor="X",
        step=Position(-2, 8),
    )
    assert parse_instruction("G is +0,-0 from H") == Offset(location="G", anchor="H", step=Position(0, 0))


def test_parse_midpoint() -> None:
    """A `between` line gives a midpoint instruction."""
    assert parse_instruction("Z is between X and Y") == Midpoint(location="Z", first="X", second="Y")


@pytest.mark.parametrize("line", ["A is at 1", "A is near B", "Z is between X", "Y is 1,2 to X"])
def test_parse_rejects_malformed_line(line: str) -> None:
    """The error quotes the offending line."""
    with pytest.raises(ValueError, match=line):
        parse_instruction(line)


def test_parse_instructions_keeps_every_line() -> None:
    """Repeated locations are not merged."""
    text = "A is at 1,2\nA is at 1,2\n"
    assert (
        parse_instructions(text)
        == (
            Fixed(
                location="A",
                position=Position(1, 2),
            ),
        )
        * 2
    )


def test_format_position() -> None:
    """A position is rendered as `x,y`."""
    assert format_position(Position(1, -3)) == "1,-3"
