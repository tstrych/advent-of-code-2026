"""Tests for the backward resolution of a single letter."""

import pytest

from days.day08.solution.constants import START_OFFSET
from days.day08.solution.extension import extend
from days.day08.solution.tracing import (
    block_step,
    block_step_by_search,
    trace_by_search,
    trace_fast,
    trace_letter,
)

pytestmark = pytest.mark.unit

SEED = "abcde"
SEED_SIZE = len(SEED)
FAR = START_OFFSET
NEAR_COUNT = 10_000
FAR_COUNT = 50


def test_seed_positions_resolve_to_seed() -> None:
    """Positions inside the seed are the seed letters."""
    assert [trace_letter(SEED, position) for position in range(SEED_SIZE)] == list(SEED)


def test_matches_forward_extension() -> None:
    """Every position agrees with the forward simulation."""
    total = 80
    letters = extend(SEED, total)
    traced = "".join(trace_letter(SEED, position) for position in range(total))
    assert traced == letters[:total]


def test_block_step_at_small_excess() -> None:
    """Excess 0, 1, 2, 3 fall in steps 1, 2, 2, 3."""
    steps = [block_step(SEED_SIZE, SEED_SIZE + excess) for excess in range(4)]
    assert steps == [1, 2, 2, 3]


def test_block_step_below_seed() -> None:
    """A position inside the seed has no step."""
    with pytest.raises(ValueError, match="seed"):
        block_step(SEED_SIZE, SEED_SIZE - 1)


def test_block_step_by_search_equals_closed_form() -> None:
    """The bisect and the isqrt formula agree, also at 1e14."""
    positions = [*range(SEED_SIZE, NEAR_COUNT), *range(FAR, FAR + FAR_COUNT)]
    for position in positions:
        assert block_step_by_search(SEED_SIZE, position) == block_step(SEED_SIZE, position)


def test_trace_fast_matches_forward_extension() -> None:
    """Every position agrees with the forward simulation."""
    total = 2000
    letters = extend(SEED, total)
    for position in range(total):
        assert trace_fast(SEED, position) == letters[position]


def test_trace_by_search_equals_trace_fast() -> None:
    """Both tracing methods agree at 1e14."""
    for position in range(FAR, FAR + FAR_COUNT):
        assert trace_by_search(SEED, position) == trace_fast(SEED, position)


def test_seed_too_short() -> None:
    """A one-letter seed cannot resolve step 2 positions."""
    with pytest.raises(ValueError, match="seed"):
        trace_letter("a", 2)
