"""Unit cases for parsing and formatting."""

import pytest

from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Midpoint,
    Offset,
    format_position,
    parse_instruction,
    parse_instructions,
)
from days.day07.tests.instructions_text import SHOVEL_ANSWER, position_at

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("A is at 10606,13707", Fixed(location="A", position=position_at("10606,13707"))),
        ("B is +17,-161 from A", Offset(location="B", anchor="A", step=position_at("17,-161"))),
        ("G is +0,-0 from H", Offset(location="G", anchor="H", step=position_at("0,0"))),
        ("SHOVEL is between F and C", Midpoint(location="SHOVEL", first="F", second="C")),
    ],
)
def test_parse_instruction(line: str, expected: Instruction) -> None:
    """Each kind of line becomes its instruction."""
    assert parse_instruction(line) == expected


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("A is at 1,2,3", "expected two numbers in instruction: A is at 1,2,3"),
        ("B is up from A", "expected two numbers"),
        ("A is near B", "expected an at, from or between instruction: A is near B"),
        ("Z is between X or Y", "expected an at, from or between"),
    ],
)
def test_parse_instruction_rejects(line: str, message: str) -> None:
    """Malformed lines raise ValueError."""
    with pytest.raises(ValueError, match=message):
        parse_instruction(line)


def test_parse_instructions_skips_blank_lines() -> None:
    """Blank lines carry no instruction."""
    parsed = parse_instructions("C is at 10,20\n\nA is +4,-8 from X\n")
    first = Fixed(location="C", position=position_at("10,20"))
    assert parsed == (first, Offset(location="A", anchor="X", step=position_at("4,-8")))


def test_parse_instructions_keeps_repeats() -> None:
    """Repeated locations are all kept."""
    assert len(parse_instructions("A is at 1,1\nA is at 1,1")) == 2


@pytest.mark.parametrize("pair", [SHOVEL_ANSWER, "-478,0"])
def test_format_position(pair: str) -> None:
    """A position renders as x,y."""
    assert format_position(position_at(pair)) == pair
