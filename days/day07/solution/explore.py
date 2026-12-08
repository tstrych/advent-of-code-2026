"""Input analysis for day 7 part 2: can two-way propagation locate X."""

from collections.abc import Sequence
from fractions import Fraction

from days.day07.solution import constants
from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Location,
    Midpoint,
    Offset,
    Position,
    parse_instructions,
)
from days.day07.solution.locations.system import Scaled

type Known = dict[Location, Scaled]


def _scaled(position: Position) -> Scaled:
    """Exact coordinates of a parsed position."""
    return Fraction(position.x), Fraction(position.y)


def _combine(first: Scaled, second: Scaled, scale: int) -> Scaled:
    """Return first + scale * second per axis."""
    left = first[0] + scale * second[0]
    right = first[1] + scale * second[1]
    return left, right


def _reflected(midpoint: Scaled, end: Scaled) -> Scaled:
    """The other end of a midpoint: 2 * midpoint - end."""
    doubled = _combine(midpoint, midpoint, 1)
    return _combine(doubled, end, -1)


def _apply_offset(offset: Offset, known: Known) -> None:
    """Offset used both ways."""
    step = _scaled(offset.step)
    directions = ((offset.anchor, offset.location, 1), (offset.location, offset.anchor, -1))
    for source, derived, scale in directions:
        if source in known and derived not in known:
            known[derived] = _combine(known[source], step, scale)


def _apply_midpoint(instruction: Midpoint, known: Known) -> None:
    """Midpoint used to find any one of the three from the other two."""
    midpoint, first, second = instruction.location, instruction.first, instruction.second
    if first in known and second in known:
        total = _combine(known[first], known[second], 1)
        known.setdefault(midpoint, (total[0] / 2, total[1] / 2))
    if midpoint in known and first in known:
        known.setdefault(second, _reflected(known[midpoint], known[first]))
    if midpoint in known and second in known:
        known.setdefault(first, _reflected(known[midpoint], known[second]))


def _apply(instruction: Instruction, known: Known) -> None:
    """Use one instruction in every direction it allows."""
    match instruction:
        case Fixed(location=location, position=position):
            known.setdefault(location, _scaled(position))
        case Offset():
            _apply_offset(instruction, known)
        case Midpoint():
            _apply_midpoint(instruction, known)


def _propagate(instructions: Sequence[Instruction]) -> Known:
    """Repeat passes until nothing new is known."""
    known: Known = {}
    progressed = True
    while progressed:
        known_before = len(known)
        for instruction in instructions:
            _apply(instruction, known)
        progressed = len(known) > known_before
    return known


def explore(text: str) -> str:
    """Report how far two-way propagation gets and whether it reaches X."""
    known = _propagate(parse_instructions(text))
    barrel_located = constants.BARREL_TARGET in known
    return f"two-way located {len(known)}; {constants.BARREL_TARGET} located {barrel_located}"
