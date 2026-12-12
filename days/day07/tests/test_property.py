"""Properties over generated inputs."""

import random
import string

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day07.solution import solve
from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Midpoint,
    Offset,
    Position,
    format_position,
    parse_instruction,
)
from days.day07.solution.locations.locating import locate_all, position_of
from days.day07.solution.locations.system import determined_position
from days.day07.tests.instructions_text import BARREL_ANSWER, EXAMPLE1, GADGET, SHOVEL_ANSWER

pytestmark = pytest.mark.property

FEW = 20
REGULAR = 30
MANY = 50
SEED_LIMIT = 4_294_967_295
SEEDS = st.integers(0, SEED_LIMIT)
NAMES = st.text(alphabet=string.ascii_uppercase, min_size=1, max_size=6)
HUGE = 1_000_000
AXES = st.integers(-HUGE, HUGE)
POSITIONS = st.builds(Position, AXES, AXES)
TRANSLATION_AXES = st.integers(-100, 100)
TRANSLATIONS = st.builds(Position, TRANSLATION_AXES, TRANSLATION_AXES)
SMALL = st.integers(-1000, 1000)
SMALL_POSITIONS = st.builds(Position, SMALL, SMALL)


def _generated(seed: int) -> solve.Puzzle:
    return solve.parse(solve.gen(random.Random(seed)))


def _translated_position(position: Position, translation: Position) -> Position:
    return Position(position.x + translation.x, position.y + translation.y)


def _translated_instruction(instruction: Instruction, translation: Position) -> Instruction:
    if isinstance(instruction, Fixed):
        return Fixed(location=instruction.location, position=_translated_position(instruction.position, translation))
    return instruction


@settings(max_examples=REGULAR)
@given(seed=SEEDS)
def test_parts_agree_with_brute(seed: int) -> None:
    """Both parts match their reference methods."""
    puzzle = _generated(seed)
    assert solve.part1(puzzle) == solve.brute1(puzzle)
    assert solve.part2(puzzle) == solve.brute2(puzzle)


@settings(max_examples=REGULAR)
@given(instruction_lines=st.permutations(EXAMPLE1.splitlines()))
def test_part1_ignores_line_order(instruction_lines: list[str]) -> None:
    """Shuffling instructions keeps the part 1 answer."""
    text = "\n".join(instruction_lines)
    assert solve.part1(solve.parse(text)) == SHOVEL_ANSWER


@settings(max_examples=REGULAR)
@given(instruction_lines=st.permutations(GADGET.splitlines()))
def test_part2_ignores_line_order(instruction_lines: list[str]) -> None:
    """Shuffling instructions keeps the part 2 answer."""
    text = "\n".join(instruction_lines)
    assert solve.part2(solve.parse(text)) == BARREL_ANSWER


@settings(max_examples=MANY)
@given(location=NAMES, anchor=NAMES, position=POSITIONS)
def test_parse_round_trip(location: str, anchor: str, position: Position) -> None:
    """Formatted lines parse back."""
    position_text = format_position(position)
    assert parse_instruction(f"{location} is at {position_text}") == Fixed(location=location, position=position)
    signed = ",".join(format(axis, "+d") for axis in position)
    expected = Offset(location=location, anchor=anchor, step=position)
    assert parse_instruction(f"{location} is {signed} from {anchor}") == expected


@settings(max_examples=REGULAR)
@given(seed=SEEDS, translation=TRANSLATIONS)
def test_translation(seed: int, translation: Position) -> None:
    """Translating every fixed position translates both answers."""
    puzzle = _generated(seed)
    translated = tuple(_translated_instruction(instruction, translation) for instruction in puzzle)
    target_position = locate_all(puzzle)["SHOVEL"]
    assert locate_all(translated)["SHOVEL"] == _translated_position(target_position, translation)
    barrel_position = determined_position(puzzle, "X")
    assert determined_position(translated, "X") == _translated_position(barrel_position, translation)


@settings(max_examples=FEW)
@given(seed=SEEDS)
def test_forward_located_are_determined(seed: int) -> None:
    """The system agrees with every forward-located position."""
    puzzle = _generated(seed)
    for location, position in locate_all(puzzle).items():
        assert determined_position(puzzle, location) == position


@settings(max_examples=MANY)
@given(first=SMALL_POSITIONS, half_gap=SMALL_POSITIONS)
def test_midpoint_symmetry(first: Position, half_gap: Position) -> None:
    """The order of the two ends does not matter."""
    midpoint_position = _translated_position(first, half_gap)
    known = {"P": first, "Q": _translated_position(midpoint_position, half_gap)}
    assert position_of(Midpoint(location="Z", first="P", second="Q"), known) == midpoint_position
    assert position_of(Midpoint(location="Z", first="Q", second="P"), known) == midpoint_position
