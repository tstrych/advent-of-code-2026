"""Instruction types, parsing and position formatting."""

from typing import NamedTuple

from days.day07.solution import constants
from lib.parsing import ints, lines
from lib.records import Record

type Location = str


class Position(NamedTuple):
    """Integer coordinates of a location."""

    x: int
    y: int


class Fixed(Record):
    """A location given by its position."""

    location: Location
    position: Position


class Offset(Record):
    """A location one step away from its anchor."""

    location: Location
    anchor: Location
    step: Position


class Midpoint(Record):
    """A location that is the midpoint of two others."""

    location: Location
    first: Location
    second: Location


type Instruction = Fixed | Offset | Midpoint


def dependencies_of(instruction: Instruction) -> tuple[Location, ...]:
    """Locations that must be known before the instruction can be used."""
    match instruction:
        case Fixed():
            return ()
        case Offset(anchor=anchor):
            return (anchor,)
        case Midpoint(first=first, second=second):
            return (first, second)


def _parse_position(word: str, line: str) -> Position:
    numbers = ints(word)
    if len(numbers) != len(Position._fields):
        raise ValueError(f"expected two numbers in instruction: {line}")
    return Position(*numbers)


def parse_instruction(line: str) -> Instruction:
    """Parse one of the three instruction kinds."""
    match line.split():
        case [location, _, constants.AT_WORD, pair]:
            return Fixed(location=location, position=_parse_position(pair, line))
        case [location, _, constants.BETWEEN_WORD, first, constants.AND_WORD, second]:
            return Midpoint(location=location, first=first, second=second)
        case [location, _, pair, constants.FROM_WORD, anchor]:
            return Offset(location=location, anchor=anchor, step=_parse_position(pair, line))
    raise ValueError(f"expected an at, from or between instruction: {line}")


def parse_instructions(text: str) -> tuple[Instruction, ...]:
    """Parse every non-empty line, keeping repeated locations."""
    return tuple(parse_instruction(line) for line in lines(text) if line)


def format_position(position: Position) -> str:
    """Render a position as `x,y`."""
    return f"{position.x},{position.y}"
