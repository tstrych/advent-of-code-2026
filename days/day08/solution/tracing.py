"""Backward resolution of a single letter to the seed."""

from collections.abc import Callable
from math import isqrt

import deal


def step_of(seed_size: int, position: int) -> int:
    """Return the step whose appended block contains the position."""
    step = 1
    while seed_size + step * (step + 1) // 2 <= position:
        step += 1
    return step


def require_beyond_seed(seed_size: int, position: int) -> None:
    """Raise unless the position lies past the seed."""
    if position < seed_size:
        raise ValueError(f"position {position} lies inside the seed of size {seed_size}, expected a later one")


def block_step(seed_size: int, position: int) -> int:
    """Return the step whose block holds the position, by the closed form."""
    require_beyond_seed(seed_size, position)
    excess = position - seed_size
    return (1 + isqrt(1 + 8 * excess)) // 2


def block_step_by_search(seed_size: int, position: int) -> int:
    """Return the step whose block holds the position, by binary search."""
    require_beyond_seed(seed_size, position)
    low, high = 1, 2 * isqrt(position) + 3
    while low < high:
        middle = (low + high + 1) // 2
        if seed_size + (middle - 1) * middle // 2 <= position:
            low = middle
        else:
            high = middle - 1
    return low


def is_not_negative(source: int) -> bool:
    """Whether a source lies inside the letters."""
    return source >= 0


@deal.post(is_not_negative)
def source_from_step(seed_size: int, position: int, step: int) -> int:
    """Return the earlier position the letter was copied from, given its step."""
    before = seed_size + (step - 1) * step // 2
    source = (2 * step - 2) - (position - before)
    if source >= before:
        raise ValueError(f"seed too short: position {position} in step {step} copies unwritten {source}")
    return source


def position_is_not_negative(position: int) -> bool:
    """Whether the position to trace is a real index."""
    return position >= 0


@deal.pre(lambda _: position_is_not_negative(_.position))
def trace_with(seed: str, position: int, find_step: Callable[[int, int], int]) -> str:
    """Hop back to the seed, locating each block with find_step."""
    while position >= len(seed):
        position = source_from_step(len(seed), position, find_step(len(seed), position))
    return seed[position]


def trace_letter(seed: str, position: int) -> str:
    """Return the letter at a 0-based position without building the letters."""
    return trace_with(seed, position, step_of)


def trace_fast(seed: str, position: int) -> str:
    """Return the letter at a 0-based position using the closed-form block step."""
    return trace_with(seed, position, block_step)


def trace_by_search(seed: str, position: int) -> str:
    """Return the letter at a 0-based position using binary search for the block."""
    return trace_with(seed, position, block_step_by_search)
