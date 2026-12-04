"""Long sequences without simulating them: cycle detection (the classic "10^9 iterations" escape)
and interval merging (work on ranges, never on individual values).
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable
from typing import overload

type Low = int
type High = int
type Interval = tuple[Low, High]


@overload
def find_cycle[State](
    state: State,
    step: Callable[[State], State],
    key: Callable[[State], Hashable] | None = None,
    total: None = None,
) -> tuple[int, int]: ...


@overload
def find_cycle[State](
    state: State,
    step: Callable[[State], State],
    key: Callable[[State], Hashable] | None = None,
    *,
    total: int,
) -> State: ...


def find_cycle[State](
    state: State,
    step: Callable[[State], State],
    key: Callable[[State], Hashable] | None = None,
    total: int | None = None,
) -> tuple[int, int] | State:
    """Iterate step() until the state (or key(state), when given) repeats.

    Returns (cycle_start, cycle_length), or, if `total` is given, the state after `total` steps.
    """
    if total == 0:
        return state
    first_seen: dict[Hashable, int] = {}
    history: list[State] = []
    fingerprint = state if key is None else key(state)
    while fingerprint not in first_seen:
        first_seen[fingerprint] = len(history)
        history.append(state)
        state = step(state)
        if len(history) == total:
            return state
        fingerprint = state if key is None else key(state)
    cycle_start = first_seen[fingerprint]
    cycle_length = len(history) - cycle_start
    if total is None:
        return cycle_start, cycle_length
    return history[cycle_start + (total - cycle_start) % cycle_length]


def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Merge inclusive intervals [low, high]; touching ones (high + 1 == next low) merge too."""
    merged: list[Interval] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1] + 1:
            last_low, last_high = merged.pop()
            merged.append((last_low, max(last_high, high)))
        else:
            merged.append((low, high))
    return merged
