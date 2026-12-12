"""Invariants of extension and tracing."""

import random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day08.solution import solve
from days.day08.solution.extension import extend
from days.day08.solution.spec import PasswordSpec
from days.day08.solution.tracing import block_step, block_step_by_search, source_from_step, trace_fast

pytestmark = pytest.mark.property

EXAMPLES = 50
SLOW_EXAMPLES = 30
LAST_NUMBER = 4_294_967_295
NEAR = 400
FAR_EXCESS = 10_000_000_000_000_000
FAR_START = 1_000_000_000_000_000
LETTERS_ASKED = 200
SIZE_MAX = 50
SEEDS = st.text(alphabet="abcde", min_size=2, max_size=6)


def _block_bounds(seed_size: int, step: int) -> range:
    before = seed_size + (step - 1) * step // 2
    return range(before, before + step)


@settings(max_examples=SLOW_EXAMPLES)
@given(number=st.integers(0, LAST_NUMBER))
def test_parts_agree_with_references(number: int) -> None:
    """Both parts match their references and use only seed letters."""
    spec = solve.parse(solve.gen(random.Random(number)))
    first = solve.part1(spec)
    second = solve.part2(spec)
    assert first == solve.brute1(spec)
    assert second == solve.brute2(spec)
    for password in (str(first), str(second)):
        assert len(password) == spec.size
        assert set(password) <= set(spec.seed)


@settings(max_examples=EXAMPLES)
@given(seed=SEEDS, position=st.integers(0, NEAR))
def test_tracing_agrees_with_extension(seed: str, position: int) -> None:
    """A traced letter is the extended letter."""
    assert trace_fast(seed, position) == extend(seed, position + 1)[position]


@settings(max_examples=EXAMPLES)
@given(seed_size=st.integers(1, 10), excess=st.integers(0, FAR_EXCESS))
def test_block_finders_agree_and_bracket(seed_size: int, excess: int) -> None:
    """Both finders return the step whose block holds the position."""
    position = seed_size + excess
    step = block_step(seed_size, position)
    assert step == block_step_by_search(seed_size, position)
    assert position in _block_bounds(seed_size, step)


@settings(max_examples=EXAMPLES)
@given(seed=SEEDS, small=st.integers(0, LETTERS_ASKED), large=st.integers(0, LETTERS_ASKED))
def test_extension_is_prefix_stable(seed: str, small: int, large: int) -> None:
    """Asking for more letters never changes earlier ones."""
    shorter = extend(seed, min(small, large))
    assert extend(seed, max(small, large)).startswith(shorter)
    letters = extend(seed, small)
    assert len(letters) >= small
    assert letters.startswith(seed)


@settings(max_examples=EXAMPLES)
@given(seed=SEEDS, excess=st.integers(0, FAR_START))
def test_hop_goes_strictly_back(seed: str, excess: int) -> None:
    """A source is earlier than the letter copied from it."""
    position = len(seed) + excess
    source = source_from_step(len(seed), position, block_step(len(seed), position))
    assert 0 <= source < position


@settings(max_examples=EXAMPLES)
@given(seed=SEEDS, start=st.integers(1, FAR_START), size=st.integers(1, SIZE_MAX))
def test_parse_round_trip(seed: str, start: int, size: int) -> None:
    """A rendered spec parses back to itself."""
    text = f"Seed: {seed}\nPassword start: {start}\nPassword length: {size}\n"
    assert solve.parse(text) == PasswordSpec(seed=seed, start=start, size=size)
