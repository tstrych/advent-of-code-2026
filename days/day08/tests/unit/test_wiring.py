"""The wiring in solve."""

import random

import pytest

from days.day08.solution import solve
from days.day08.solution.spec import PasswordSpec

pytestmark = pytest.mark.unit

EXAMPLE_SPEC = PasswordSpec(seed="abcde", start=60, size=8)
OFFSET = 100_000_000_000_000
FIRST = 59
SHORT_POSITIONS = range(OFFSET, OFFSET + 3)
EXAMPLE_FIRST = OFFSET + FIRST
EXAMPLE_POSITIONS = range(EXAMPLE_FIRST, EXAMPLE_FIRST + 8)


def test_offset_positions() -> None:
    """The offset is added to the 0-based start."""
    assert solve.offset_positions(PasswordSpec(seed="ab", start=1, size=3)) == SHORT_POSITIONS
    assert solve.offset_positions(EXAMPLE_SPEC) == EXAMPLE_POSITIONS


def test_references_solve_example() -> None:
    """Both references read the example passwords."""
    assert solve.brute1(EXAMPLE_SPEC) == "dceacbed"
    assert solve.brute2(EXAMPLE_SPEC) == "edebcaac"


def test_gen_parses() -> None:
    """Generated text parses with a seed from the small alphabet."""
    spec = solve.parse(solve.gen(random.Random(1)))
    assert isinstance(spec, PasswordSpec)
    assert set(spec.seed) <= set("abcde")
