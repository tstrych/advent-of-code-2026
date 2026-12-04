"""Shortest-path search over any hashable state: BFS (unweighted) and Dijkstra (weighted).

Both stop early once `goal(state)` holds for the state being expanded, and return the distances found so far;
the default goal, `never`, explores everything reachable.
"""

from __future__ import annotations

import heapq
import itertools
import math
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator

type StepCost = int
type WeightedEdges[State] = Iterable[tuple[State, StepCost]]
type Frontier[State] = list[tuple[int, int, State]]


def never(_state: object) -> bool:
    """The goal that is never reached: search the whole reachable space."""
    return False


def _unseen[State](candidates: Iterable[State], dist: dict[State, int]) -> list[State]:
    return [candidate for candidate in candidates if candidate not in dist]


def bfs[State: Hashable](
    start: State,
    neighbors: Callable[[State], Iterable[State]],
    goal: Callable[[State], bool] = never,
) -> dict[State, int]:
    """Unweighted shortest distances from `start`."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if goal(current):
            return dist
        for following in _unseen(neighbors(current), dist):
            dist[following] = dist[current] + 1
            queue.append(following)
    return dist


def _improvements[State](
    cost: int,
    edges: WeightedEdges[State],
    dist: dict[State, int],
) -> list[tuple[State, int]]:
    candidates = ((following, cost + step_cost) for following, step_cost in edges)
    return [(following, new_cost) for following, new_cost in candidates if _shorter(new_cost, following, dist)]


def _shorter[State](new_cost: int, state: State, dist: dict[State, int]) -> bool:
    known = dist.get(state, math.inf)
    return new_cost < known


type Improvements[State] = list[tuple[State, int]]


def _push_all[State](frontier: Frontier[State], improved: Improvements[State], order: Iterator[int]) -> None:
    for following, new_cost in improved:
        heapq.heappush(frontier, (new_cost, next(order), following))


def dijkstra[State: Hashable](
    start: State,
    neighbors: Callable[[State], WeightedEdges[State]],
    goal: Callable[[State], bool] = never,
) -> dict[State, int]:
    """Weighted shortest distances; neighbors(state) yields (next_state, cost). States need not be orderable."""
    dist = {start: 0}
    order = itertools.count(1)
    frontier: Frontier[State] = [(0, 0, start)]
    while frontier:
        cost, _, current = heapq.heappop(frontier)
        if cost > dist.get(current, math.inf):
            continue
        if goal(current):
            return dist
        improved = _improvements(cost, neighbors(current), dist)
        dist.update(improved)
        _push_all(frontier, improved, order)
    return dist
