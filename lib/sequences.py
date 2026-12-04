"""Long sequences without simulating them.

Cycle detection (the classic "10^9 iterations" escape) and interval merging (work on ranges, never on
individual values).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Hashable, Iterable

import deal

type Low = int
type High = int
type Interval = tuple[Low, High]
type Fingerprint[State] = Callable[[State], Hashable]


def whole_state(state: Hashable) -> Hashable:
    """The default fingerprint: the state itself."""
    return state


def _walk[State](
    state: State,
    step: Callable[[State], State],
    key: Fingerprint[State],
    limit: float,
) -> tuple[list[State], int]:
    """States after 0, 1, 2, ... steps until a fingerprint repeats or `limit` steps were taken.

    Returns (history, first index of the last state's fingerprint); history[i] is the state after i steps.
    """
    first_seen: dict[Hashable, int] = {}
    history = [state]
    fingerprint = key(state)
    while fingerprint not in first_seen and len(history) <= limit:
        first_seen[fingerprint] = len(history) - 1
        state = step(state)
        history.append(state)
        fingerprint = key(state)
    return history, first_seen.get(fingerprint, len(history) - 1)


def is_cycle_span(span: tuple[int, int]) -> bool:
    """The postcondition of find_cycle: the cycle starts at step 0 or later and is at least one step long."""
    cycle_start, cycle_length = span
    return cycle_start >= 0 and cycle_length >= 1


@deal.post(is_cycle_span)
def find_cycle[State](
    state: State,
    step: Callable[[State], State],
    key: Fingerprint[State] = whole_state,
) -> tuple[int, int]:
    """Iterate step() until the state (or key(state)) repeats: (cycle_start, cycle_length)."""
    history, cycle_start = _walk(state, step, key, math.inf)
    return cycle_start, len(history) - 1 - cycle_start


def state_after[State](
    state: State,
    step: Callable[[State], State],
    total: int,
    key: Fingerprint[State] = whole_state,
) -> State:
    """The state after `total` steps, jumping over whole cycles once the state (or key(state)) repeats."""
    history, cycle_start = _walk(state, step, key, total)
    if total < len(history):
        return history[total]
    cycle_length = len(history) - 1 - cycle_start
    return history[cycle_start + (total - cycle_start) % cycle_length]


def _gap(earlier: Interval, later: Interval) -> int:
    """How far the later interval starts above the end of the earlier one."""
    return later[0] - earlier[1]


def are_sorted_and_disjoint(intervals: list[Interval]) -> bool:
    """The postcondition of merge_intervals: each interval ends more than one below the next one's start."""
    gaps = itertools.starmap(_gap, itertools.pairwise(intervals))
    return all(gap > 1 for gap in gaps)


def _merged(intervals: Iterable[Interval]) -> list[Interval]:
    merged: list[Interval] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1] + 1:
            last_low, last_high = merged.pop()
            merged.append((last_low, max(last_high, high)))
        else:
            merged.append((low, high))
    return merged


@deal.post(are_sorted_and_disjoint)
def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Merge inclusive intervals [low, high]; touching ones (high + 1 == next low) merge too."""
    return _merged(intervals)
