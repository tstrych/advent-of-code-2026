"""Depth-first reference locator and random small inputs."""

import itertools
import random
import string
from collections.abc import Iterator, Sequence
from enum import Enum, auto

from days.day07.solution import constants
from days.day07.solution.locations.instructions import (
    Instruction,
    Location,
    Position,
    dependencies_of,
    format_position,
)
from days.day07.solution.locations.locating import position_of


class _Kind(Enum):
    FIXED = auto()
    OFFSET = auto()
    MIDPOINT = auto()


class _DepthFirst:
    def __init__(self, instructions: Sequence[Instruction]) -> None:
        self._by_location: dict[Location, list[Instruction]] = {}
        for instruction in instructions:
            self._by_location.setdefault(instruction.location, []).append(instruction)

    def locate(self, location: Location, visiting: frozenset[Location]) -> Position:
        deeper = visiting | {location}
        for instruction in self._by_location.get(location, []):
            dependencies = dependencies_of(instruction)
            if deeper.intersection(dependencies):
                continue
            try:
                known = {dependency: self.locate(dependency, deeper) for dependency in dependencies}
            except LookupError:
                continue
            return position_of(instruction, known)
        raise LookupError(f"no usable instruction locates {location}")


def locate_target(instructions: Sequence[Instruction], target: Location) -> Position:
    """Locate one location by recursing into its dependencies."""
    return _DepthFirst(instructions).locate(target, frozenset())


def _fresh_locations() -> Iterator[Location]:
    reserved = {constants.TARGET, constants.BARREL_TARGET}
    for length in itertools.count(1):
        for letters in itertools.product(string.ascii_uppercase, repeat=length):
            location = "".join(letters)
            if location not in reserved:
                yield location


def _random_position(rng: random.Random) -> Position:
    span = constants.GENERATED_SPAN
    return Position(rng.randint(0, span), rng.randint(0, span))


def _random_step(rng: random.Random) -> Position:
    reach = constants.GENERATED_STEP
    return Position(rng.randint(-reach, reach), rng.randint(-reach, reach))


def _signed_step(step: Position) -> str:
    return ",".join(format(axis, "+d") for axis in step)


def _difference(position: Position, step: Position) -> Position:
    return Position(position.x - step.x, position.y - step.y)


class _Generator:
    def __init__(self, rng: random.Random) -> None:
        self.instruction_lines: list[str] = []
        self._rng = rng
        self._fresh = _fresh_locations()
        self._built: list[Location] = []

    def build(self, location: Location, position: Position, depth: int) -> None:
        self._built.append(location)
        kind = self._rng.choice(tuple(_Kind)) if depth else _Kind.FIXED
        match kind:
            case _Kind.FIXED:
                position_text = format_position(position)
                self.instruction_lines.append(f"{location} is at {position_text}")
            case _Kind.OFFSET:
                self._build_offset(location, position, depth - 1)
            case _Kind.MIDPOINT:
                self._build_midpoint(location, position, depth - 1)

    def add_gadget(self) -> None:
        barrel = _random_position(self._rng)
        step = _random_step(self._rng)
        second = next(self._fresh)
        first = next(self._fresh)
        self.instruction_lines.append(f"{first} is {_signed_step(step)} from {constants.BARREL_TARGET}")
        self.instruction_lines.append(f"{constants.BARREL_TARGET} is between {first} and {second}")
        second_position = _difference(barrel, step)
        self.build(second, second_position, self._rng.randint(0, constants.GENERATED_DEPTH))

    def add_noise(self) -> None:
        for _ in range(self._rng.randint(0, constants.GENERATED_NOISE)):
            reused = self._rng.choice(self._built)
            location = self._rng.choice((next(self._fresh), reused))
            undefined = next(self._fresh)
            self.instruction_lines.append(f"{location} is +1,-1 from {undefined}")

    def _build_offset(self, location: Location, position: Position, depth: int) -> None:
        anchor = next(self._fresh)
        step = _random_step(self._rng)
        self.instruction_lines.append(f"{location} is {_signed_step(step)} from {anchor}")
        self.build(anchor, _difference(position, step), depth)

    def _build_midpoint(self, location: Location, position: Position, depth: int) -> None:
        first = next(self._fresh)
        second = next(self._fresh)
        first_position = _random_position(self._rng)
        doubled = Position(*(constants.MIDPOINT_DIVISOR * axis for axis in position))
        self.instruction_lines.append(f"{location} is between {first} and {second}")
        self.build(first, first_position, depth)
        self.build(second, _difference(doubled, first_position), depth)


def generate_text(rng: random.Random) -> str:
    """Random small input whose target and barrel can both be located."""
    generator = _Generator(rng)
    depth = rng.randint(0, constants.GENERATED_DEPTH)
    generator.build(constants.TARGET, _random_position(rng), depth)
    generator.add_gadget()
    generator.add_noise()
    rng.shuffle(generator.instruction_lines)
    return "\n".join(generator.instruction_lines)
