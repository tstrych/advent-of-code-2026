"""Shared helpers for daily solutions. Import explicitly, e.g. `from lib.aoc import bfs, lines`."""

from __future__ import annotations

import heapq
import math
import os
import re
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Mapping
from concurrent.futures import ProcessPoolExecutor
from typing import overload

type Point = tuple[int, int]  # (row, col)
type Grid = dict[Point, str]
type Interval = tuple[int, int]  # inclusive [low, high]
type WeightedEdges[State] = Iterable[tuple[State, int]]  # (next_state, cost) pairs

_INT_PATTERN = re.compile(r"-?\d+")
_FALLBACK_WORKERS = 4  # when os.cpu_count() is unknown
_CHUNKS_PER_WORKER = 4  # several chunks per worker balance uneven task costs

# --- directions as (d_row, d_col); row grows downwards -----------------------------------------
NORTH: Point = (-1, 0)
EAST: Point = (0, 1)
SOUTH: Point = (1, 0)
WEST: Point = (0, -1)
DIRS4: tuple[Point, ...] = (NORTH, EAST, SOUTH, WEST)  # clockwise
NORTH_EAST: Point = (-1, 1)
SOUTH_EAST: Point = (1, 1)
SOUTH_WEST: Point = (1, -1)
NORTH_WEST: Point = (-1, -1)
DIRS8: tuple[Point, ...] = (*DIRS4, NORTH_EAST, SOUTH_EAST, SOUTH_WEST, NORTH_WEST)


# --- parsing ------------------------------------------------------------------------------------


def ints(text: str) -> list[int]:
    """All integers in a string (handles negatives)."""
    return [int(token) for token in _INT_PATTERN.findall(text)]


def lines(text: str) -> list[str]:
    """Non-empty-trimmed lines of the input."""
    return text.strip("\n").split("\n")


def blocks(text: str) -> list[str]:
    """Split on blank lines."""
    return text.strip("\n").split("\n\n")


# --- grids: (row, col) tuples ------------------------------------------------------------------
def grid(text: str) -> tuple[Grid, int, int]:
    """Return ({(row, col): char}, height, width)."""
    rows = lines(text)
    cells: Grid = {}
    for row, line in enumerate(rows):
        cells.update({(row, col): char for col, char in enumerate(line)})
    return cells, len(rows), len(rows[0])


def grid_find(cells: Mapping[Point, str], char: str) -> list[Point]:
    """All positions holding `char`."""
    return [point for point, cell in cells.items() if cell == char]


def nbrs4(point: Point) -> list[Point]:
    """The 4 orthogonal neighbours (N E S W); no bounds check."""
    row, col = point
    return [(row + d_row, col + d_col) for d_row, d_col in DIRS4]


def nbrs8(point: Point) -> list[Point]:
    """The 8 neighbours including diagonals; no bounds check."""
    row, col = point
    return [(row + d_row, col + d_col) for d_row, d_col in DIRS8]


# --- search ------------------------------------------------------------------------------------
def bfs[State: Hashable](
    start: State,
    neighbors: Callable[[State], Iterable[State]],
    goal: Callable[[State], bool] | None = None,
) -> dict[State, int]:
    """Unweighted shortest distances from `start`. Stops early once goal(state) is popped."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if goal is not None and goal(current):
            return dist
        for following in neighbors(current):
            if following not in dist:
                dist[following] = dist[current] + 1
                queue.append(following)
    return dist


def dijkstra[State: Hashable](
    start: State,
    neighbors: Callable[[State], WeightedEdges[State]],
    goal: Callable[[State], bool] | None = None,
) -> dict[State, int]:
    """Weighted shortest distances; neighbors(state) yields (next_state, cost). States need not be orderable."""
    dist = {start: 0}
    heap: list[tuple[int, int, State]] = [(0, 0, start)]
    tiebreak = 0
    while heap:
        cost, _, current = heapq.heappop(heap)
        if cost > dist.get(current, math.inf):
            continue
        if goal is not None and goal(current):
            return dist
        for following, step_cost in neighbors(current):
            new_cost = cost + step_cost
            if new_cost < dist.get(following, math.inf):
                dist[following] = new_cost
                tiebreak += 1
                heapq.heappush(heap, (new_cost, tiebreak, following))
    return dist


# --- the classic "10^9 iterations" escape ------------------------------------------------------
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


# --- parallelism: last resort (<= cores x speedup); fix the algorithm first --------------------
type Task[Arg, Out] = Callable[[Arg], Out]


def pmap[Arg, Out](
    func: Task[Arg, Out],
    inputs: Iterable[Arg],
    chunksize: int | None = None,
) -> list[Out]:
    """Parallel map over processes (true parallelism for CPU-bound work).

    `func` must be a top-level function in a solution module (lambdas/closures can't be pickled).
    """
    tasks = list(inputs)
    workers = os.cpu_count() or _FALLBACK_WORKERS
    chunk = chunksize or max(1, len(tasks) // (workers * _CHUNKS_PER_WORKER))
    with ProcessPoolExecutor(workers) as executor:
        return list(executor.map(func, tasks, chunksize=chunk))
