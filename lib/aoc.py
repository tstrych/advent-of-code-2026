"""Shared helpers. Import with: from lib.aoc import *"""

from __future__ import annotations

import heapq
import math
import re
from collections import Counter, defaultdict, deque
from functools import cache
from itertools import combinations, pairwise, permutations, product

__all__ = [
    "DIRS4",
    "DIRS8",
    "Counter",
    "bfs",
    "blocks",
    "cache",
    "combinations",
    "defaultdict",
    "deque",
    "dijkstra",
    "find_cycle",
    "grid",
    "grid_find",
    "heapq",
    "ints",
    "lines",
    "math",
    "merge_intervals",
    "nbrs4",
    "nbrs8",
    "pairwise",
    "permutations",
    "pmap",
    "product",
    "re",
]

_INT = re.compile(r"-?\d+")


def ints(s: str) -> list[int]:
    """All integers in a string (handles negatives)."""
    return [int(x) for x in _INT.findall(s)]


def lines(text: str) -> list[str]:
    return text.strip("\n").split("\n")


def blocks(text: str) -> list[str]:
    """Split on blank lines."""
    return text.strip("\n").split("\n\n")


# --- grids: complex numbers are compact; use (r, c) tuples ---------------
DIRS4 = [(-1, 0), (0, 1), (1, 0), (0, -1)]  # N E S W (clockwise)
DIRS8 = DIRS4 + [(-1, 1), (1, 1), (1, -1), (-1, -1)]


def grid(text: str) -> tuple[dict[tuple[int, int], str], int, int]:
    """Return ({(r,c): ch}, height, width)."""
    ls = lines(text)
    return {(r, c): ch for r, row in enumerate(ls) for c, ch in enumerate(row)}, len(ls), len(ls[0])


def grid_find(g: dict, ch: str) -> list[tuple[int, int]]:
    return [p for p, v in g.items() if v == ch]


def nbrs4(p):
    r, c = p
    return [(r + dr, c + dc) for dr, dc in DIRS4]


def nbrs8(p):
    r, c = p
    return [(r + dr, c + dc) for dr, dc in DIRS8]


# --- search ---------------------------------------------------------------
def bfs(start, neighbors, goal=None) -> dict:
    """Unweighted shortest distances. neighbors(state) -> iterable. Stops early at goal(state)."""
    dist = {start: 0}
    q = deque([start])
    while q:
        s = q.popleft()
        if goal and goal(s):
            return dist
        for n in neighbors(s):
            if n not in dist:
                dist[n] = dist[s] + 1
                q.append(n)
    return dist


def dijkstra(start, neighbors, goal=None) -> dict:
    """neighbors(state) -> iterable of (next_state, cost). States must be orderable or hashable+tiebreak."""
    dist = {start: 0}
    pq = [(0, 0, start)]
    tick = 0
    while pq:
        d, _, s = heapq.heappop(pq)
        if d > dist.get(s, math.inf):
            continue
        if goal and goal(s):
            return dist
        for n, w in neighbors(s):
            nd = d + w
            if nd < dist.get(n, math.inf):
                dist[n] = nd
                tick += 1
                heapq.heappush(pq, (nd, tick, n))
    return dist


# --- the classic "10^9 iterations" escape ----------------------------------
def find_cycle(state, step, key=lambda s: s, total: int | None = None):
    """Iterate step() until a state repeats.
    Returns (start, length) or, if total given, the state after `total` steps."""
    seen: dict = {}
    history = []
    i = 0
    while (k := key(state)) not in seen:
        seen[k] = i
        history.append(state)
        state = step(state)
        i += 1
        if total is not None and i == total:
            return state
    start, length = seen[k], i - seen[k]
    if total is None:
        return start, length
    return history[start + (total - start) % length]


def merge_intervals(iv: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge inclusive intervals [a, b]."""
    out: list[list[int]] = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(x) for x in out]


# --- parallelism: last resort (≤ cores× speedup); fix the algorithm first -------------------
def pmap(fn, items, chunksize: int | None = None) -> list:
    """Parallel map over processes (true parallelism for CPU-bound work).
    `fn` must be a top-level function in solution.py (lambdas/closures can't be pickled)."""
    import os
    from concurrent.futures import ProcessPoolExecutor

    items = list(items)
    workers = os.cpu_count() or 4
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(fn, items, chunksize=chunksize or max(1, len(items) // (workers * 4))))
