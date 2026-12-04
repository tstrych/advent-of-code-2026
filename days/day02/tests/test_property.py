"""Property tests for parsing, distances and the greedy order."""

from collections import Counter
from typing import Final

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day02.solution import solve
from days.day02.solution.colors import (
    Color,
    distance,
    farthest_available,
    greedy_order,
    total_distance,
)

pytestmark = pytest.mark.property

EXAMPLES: Final = 50
MAX_LENGTH: Final = 12
STRIP_LETTERS: Final = "roygbv"
CYCLE_LENGTH: Final = len(STRIP_LETTERS)

colors = st.sampled_from(Color)
programs = st.lists(colors, max_size=MAX_LENGTH).map(tuple)
non_empty_programs = st.lists(colors, min_size=1, max_size=MAX_LENGTH).map(
    tuple,
)
letters = st.text(alphabet=STRIP_LETTERS, max_size=MAX_LENGTH)
color_counts = st.dictionaries(colors, st.integers(1, 3), min_size=1).map(
    Counter,
)


@settings(max_examples=EXAMPLES)
@given(letters)
def test_parse_round_trip(text: str) -> None:
    """Parsed colours spell the original letters."""
    spelled = "".join(STRIP_LETTERS[color] for color in solve.parse(text))
    assert spelled == text


@settings(max_examples=EXAMPLES)
@given(colors, colors)
def test_distance_lands_on_target(current: Color, target: Color) -> None:
    """A move is within one cycle and ends on the target colour."""
    steps = distance(current, target)
    assert 1 <= steps <= CYCLE_LENGTH
    assert (current + steps) % CYCLE_LENGTH == target


@settings(max_examples=EXAMPLES)
@given(letters)
def test_part1_matches_strip_walk(text: str) -> None:
    """Walking an explicit strip gives the same distance."""
    strip = STRIP_LETTERS * (CYCLE_LENGTH * (len(text) + 1))
    position = 0
    for letter in text:
        position = strip.index(letter, position + 1)
    assert solve.part1(solve.parse(text)) == position


@settings(max_examples=EXAMPLES)
@given(programs)
def test_totals_are_bounded(program: tuple[Color, ...]) -> None:
    """Every move costs between one step and a full cycle."""
    longest = CYCLE_LENGTH * len(program)
    assert len(program) <= total_distance(program) <= longest
    assert len(program) <= int(solve.part2(program)) <= longest


@settings(max_examples=EXAMPLES)
@given(non_empty_programs, programs)
def test_total_distance_is_additive(
    head: tuple[Color, ...],
    tail: tuple[Color, ...],
) -> None:
    """A concatenated program costs the sum of its pieces."""
    pieces = total_distance(head) + total_distance(tail, start=head[-1])
    assert total_distance(head + tail) == pieces


@settings(max_examples=EXAMPLES)
@given(programs)
def test_greedy_order_is_a_permutation(program: tuple[Color, ...]) -> None:
    """Reordering keeps the same colours."""
    order = greedy_order(program)
    assert len(order) == len(program)
    assert Counter(order) == Counter(program)


@settings(max_examples=EXAMPLES)
@given(programs, st.data())
def test_part2_ignores_input_order(
    program: tuple[Color, ...],
    source: st.DataObject,
) -> None:
    """Shuffling the program does not change part two."""
    shuffled = tuple(source.draw(st.permutations(program)))
    assert solve.part2(shuffled) == solve.part2(program)


@settings(max_examples=EXAMPLES)
@given(colors, color_counts)
def test_farthest_available_is_maximal(
    current: Color,
    counts: Counter[Color],
) -> None:
    """No available colour is farther than the chosen one."""
    best = farthest_available(current, counts)
    assert counts[best] > 0
    reachable = [distance(current, color) for color in counts if counts[color]]
    assert distance(current, best) == max(reachable)


@settings(max_examples=EXAMPLES)
@given(non_empty_programs)
def test_greedy_order_follows_the_rule(program: tuple[Color, ...]) -> None:
    """Replaying the rule reproduces every step."""
    remaining = Counter(program)
    previous = Color.RED
    for chosen in greedy_order(program):
        assert chosen == farthest_available(previous, remaining)
        remaining[chosen] -= 1
        previous = chosen
