"""Property tests of the shortest period."""

import itertools

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from days.day04.solution.constants import UNKNOWN_COLOR
from days.day04.solution.period import fits_period, shortest_period
from days.day04.solution.solve import part1

pytestmark = pytest.mark.property

COLORS = "roygbv"
BRUTE_FORCE_LENGTH = 6
MAX_EXAMPLES = 50
STRIPES = f"{COLORS}{UNKNOWN_COLOR}"

barcodes = st.text(alphabet=STRIPES, min_size=1, max_size=10)
seeds = st.text(alphabet=COLORS, min_size=1, max_size=4)
copy_counts = st.integers(min_value=1, max_value=4)


def _prints(instruction: tuple[str, ...], barcode: str) -> bool:
    printed = itertools.cycle(instruction)
    pairs = zip(barcode, printed, strict=False)
    return all(stripe in {UNKNOWN_COLOR, color} for stripe, color in pairs)


def _brute_force_period(barcode: str) -> int:
    return next(
        period
        for period in range(1, len(barcode) + 1)
        if any(_prints(instruction, barcode) for instruction in itertools.product(COLORS, repeat=period))
    )


@settings(max_examples=MAX_EXAMPLES)
@given(barcodes)
def test_period_is_within_length(barcode: str) -> None:
    """The period lies between one and the barcode length."""
    assert 1 <= shortest_period(barcode) <= len(barcode)


@settings(max_examples=MAX_EXAMPLES)
@given(barcodes)
def test_period_fits_and_is_minimal(barcode: str) -> None:
    """The period fits and no smaller one does."""
    period = shortest_period(barcode)
    assert fits_period(barcode, period)
    assert not any(fits_period(barcode, smaller) for smaller in range(1, period))


@settings(max_examples=MAX_EXAMPLES)
@given(barcodes)
def test_period_agrees_with_brute_force(barcode: str) -> None:
    """Trying every instruction string gives the same period."""
    assume(len(barcode) <= BRUTE_FORCE_LENGTH)
    assert shortest_period(barcode) == _brute_force_period(barcode)


@settings(max_examples=MAX_EXAMPLES)
@given(barcodes, st.data())
def test_masking_never_increases_period(barcode: str, drawn: st.DataObject) -> None:
    """Hiding one stripe cannot make the period longer."""
    index = drawn.draw(st.integers(min_value=0, max_value=len(barcode) - 1))
    head, tail = barcode[:index], barcode[index + 1 :]
    masked = UNKNOWN_COLOR.join((head, tail))
    assert shortest_period(masked) <= shortest_period(barcode)


@settings(max_examples=MAX_EXAMPLES)
@given(seeds, copy_counts)
def test_repetition_keeps_period(seed: str, copies: int) -> None:
    """Repeating a string never shortens its period nor lengthens it past the seed; whole repeats keep it.

    "bgb" has period 2 but "bgbbgb" has period 3: the seam puts two b's together.
    """
    seed_period = shortest_period(seed)
    repeated_period = shortest_period(seed * copies)
    assert seed_period <= repeated_period <= len(seed)
    if len(seed) % seed_period == 0:
        assert repeated_period == seed_period


@settings(max_examples=MAX_EXAMPLES)
@given(st.lists(barcodes, min_size=1, max_size=6))
def test_part1_ignores_line_order(puzzle: list[str]) -> None:
    """Part 1 is the order independent sum of the periods."""
    total = sum(shortest_period(barcode) for barcode in puzzle)
    assert part1(puzzle) == total
    assert part1(list(reversed(puzzle))) == total
