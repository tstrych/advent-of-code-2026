"""Locate positions by repeating passes until nothing new is known."""

from collections.abc import Mapping, Sequence

import deal

from days.day07.solution.constants import MIDPOINT_DIVISOR
from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Location,
    Midpoint,
    Offset,
    Position,
    dependencies_of,
)


def is_ready(instruction: Instruction, known: Mapping[Location, Position]) -> bool:
    """Tell whether every dependency of the instruction is known."""
    return all(location in known for location in dependencies_of(instruction))


def _midpoint_of(location: Location, first: Position, second: Position) -> Position:
    sum_x = first.x + second.x
    sum_y = first.y + second.y
    if sum_x % MIDPOINT_DIVISOR or sum_y % MIDPOINT_DIVISOR:
        raise ValueError(f"midpoint of {location} is not integral: {sum_x},{sum_y}")
    return Position(sum_x // MIDPOINT_DIVISOR, sum_y // MIDPOINT_DIVISOR)


def position_of(instruction: Instruction, known: Mapping[Location, Position]) -> Position:
    """Position given by a ready instruction."""
    match instruction:
        case Fixed(position=position):
            return position
        case Offset(anchor=anchor, step=step):
            anchor_position = known[anchor]
            return Position(anchor_position.x + step.x, anchor_position.y + step.y)
        case Midpoint(location=location, first=first, second=second):
            return _midpoint_of(location, known[first], known[second])


def known_are_named(instructions: Sequence[Instruction], known: Mapping[Location, Position]) -> bool:
    """Whether every known key is some instruction's location."""
    return set(known) <= {instruction.location for instruction in instructions}


@deal.ensure(lambda _: known_are_named(_.instructions, _.result))
def locate_all(instructions: Sequence[Instruction]) -> Mapping[Location, Position]:
    """Positions of every location that repeated passes over ready instructions can locate."""
    known: dict[Location, Position] = {}
    progressed = True
    while progressed:
        known_before = len(known)
        for instruction in instructions:
            if instruction.location not in known and is_ready(instruction, known):
                known[instruction.location] = position_of(instruction, known)
        progressed = len(known) > known_before
    return known
