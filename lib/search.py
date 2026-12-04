"""Shortest-path search over any hashable state: BFS (unweighted) and Dijkstra (weighted).

Both stop early once `goal(state)` holds for the state being expanded, and return the distances found so far;
the default goal, `never`, explores everything reachable.

The public functions carry the deal contract and delegate to an undecorated private one: mutmut skips decorated
functions, so the algorithm itself lives where mutation testing reaches it.
"""

from __future__ import annotations

import heapq
import itertools
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping

import deal

type StepCost = int
type WeightedEdges[State] = Iterable[tuple[State, StepCost]]
type Frontier[State] = list[tuple[int, int, State]]


def never(_state: object) -> bool:
    """The goal that is never reached: search the whole reachable space."""
    return False


def starts_at_zero(start: Hashable, *_search: object, **call: object) -> bool:
    """The postcondition of bfs and dijkstra: the start is at distance 0 and no distance is negative.

    deal hands an `ensure` validator the call's own arguments plus the returned distances as `result=`.
    """
    distances = call["result"]
    if not isinstance(distances, Mapping):
        return False
    lengths = distances.values()
    return distances[start] == 0 and all(length >= 0 for length in lengths)


def _breadth_first[State](
    start: State,
    neighbors: Callable[[State], Iterable[State]],
    goal: Callable[[State], bool],
) -> dict[State, int]:
    distances = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if goal(current):
            return distances
        for following in neighbors(current):
            if following not in distances:
                distances[following] = distances[current] + 1
                queue.append(following)
    return distances


@deal.ensure(starts_at_zero)
def bfs[State: Hashable](
    start: State,
    neighbors: Callable[[State], Iterable[State]],
    goal: Callable[[State], bool] = never,
) -> dict[State, int]:
    """Unweighted shortest distances from `start`."""
    return _breadth_first(start, neighbors, goal)


def _fresh_pops[State](
    frontier: Frontier[State],
    distances: dict[State, int],
) -> Iterator[tuple[int, State]]:
    """Pop the frontier cheapest first, skipping entries a cheaper path to the same state has superseded."""
    while frontier:
        cost, _, current = heapq.heappop(frontier)
        if cost == distances[current]:
            yield cost, current


def _cheapest_first[State](
    start: State,
    neighbors: Callable[[State], WeightedEdges[State]],
    goal: Callable[[State], bool],
) -> dict[State, int]:
    distances = {start: 0}
    order = itertools.count(1)
    frontier = [(0, 0, start)]
    for cost, current in _fresh_pops(frontier, distances):
        if goal(current):
            return distances
        for following, step_cost in neighbors(current):
            new_cost = cost + step_cost
            if following not in distances or new_cost < distances[following]:
                distances[following] = new_cost
                heapq.heappush(frontier, (new_cost, next(order), following))
    return distances


@deal.ensure(starts_at_zero)
def dijkstra[State: Hashable](
    start: State,
    neighbors: Callable[[State], WeightedEdges[State]],
    goal: Callable[[State], bool] = never,
) -> dict[State, int]:
    """Weighted shortest distances; neighbors(state) yields (next_state, cost). States need not be orderable.

    Every state pushed on the frontier has its cost in `distances`. The middle element of a frontier entry is an
    insertion counter, so equal costs never compare states.
    """
    return _cheapest_first(start, neighbors, goal)
