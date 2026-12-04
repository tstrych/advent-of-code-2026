"""Shortest-path search over any hashable state: BFS (unweighted) and Dijkstra (weighted).

Both stop early once `goal(state)` holds for the state being expanded, and return the distances found so far;
the default goal, `never`, explores everything reachable.
"""

from __future__ import annotations

import heapq
import itertools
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


def _fresh_pops[State](
    frontier: Frontier[State],
    dist: dict[State, int],
) -> Iterator[tuple[int, State]]:
    """Pop the frontier cheapest first, skipping entries a cheaper path to the same state has superseded."""
    while frontier:
        cost, _, current = heapq.heappop(frontier)
        if cost == dist[current]:
            yield cost, current


def dijkstra[State: Hashable](
    start: State,
    neighbors: Callable[[State], WeightedEdges[State]],
    goal: Callable[[State], bool] = never,
) -> dict[State, int]:
    """Weighted shortest distances; neighbors(state) yields (next_state, cost). States need not be orderable.

    Every state pushed on the frontier has its cost in `dist`. The middle element of a frontier entry is an
    insertion counter, so equal costs never compare states.
    """
    dist = {start: 0}
    order = itertools.count(1)
    frontier = [(0, 0, start)]
    for cost, current in _fresh_pops(frontier, dist):
        if goal(current):
            return dist
        for following, step_cost in neighbors(current):
            new_cost = cost + step_cost
            if following not in dist or new_cost < dist[following]:
                dist[following] = new_cost
                heapq.heappush(frontier, (new_cost, next(order), following))
    return dist
