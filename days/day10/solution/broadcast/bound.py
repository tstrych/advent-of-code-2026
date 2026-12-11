"""Exact fewest broadcasts for small groups of mazes, combined into an A* estimate."""

import itertools
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass

import deal

from days.day10.solution.broadcast.maze import Maze, Predecessors, predecessors
from days.day10.solution.constants import GROUP_SIZE

type Formation = tuple[int, ...]
type Bound = dict[Formation, int]


def _earlier_formations(
    predecessors_by_maze: tuple[Predecessors, ...],
    formation: Formation,
) -> Iterator[Formation]:
    for direction_predecessors in zip(*predecessors_by_maze, strict=True):
        paired = zip(direction_predecessors, formation, strict=True)
        yield from itertools.product(*(predecessors_of[position] for predecessors_of, position in paired))


def is_small_group(group: tuple[Maze, ...]) -> bool:
    """Whether the group is small enough for a reverse BFS over its formations."""
    return len(group) <= GROUP_SIZE


def is_covered(estimate: Estimate, formation: Formation) -> bool:
    """Whether the estimate has a bound for the formation."""
    return estimate.covers(formation)


@deal.pre(is_small_group)
def group_bound(group: tuple[Maze, ...]) -> Bound:
    """Reverse BFS from the shelters: broadcasts left from every formation that can finish."""
    predecessors_by_maze = tuple(predecessors(maze) for maze in group)
    shelter_formation = tuple(maze.shelter for maze in group)
    bound = {shelter_formation: 0}
    queue = deque([shelter_formation])
    while queue:
        formation = queue.popleft()
        further = bound[formation] + 1
        for earlier in _earlier_formations(predecessors_by_maze, formation):
            if earlier not in bound:
                bound[earlier] = further
                queue.append(earlier)
    return bound


@dataclass(frozen=True)
class Estimate:
    """A lower bound on the broadcasts left: the largest bound over all groups of mazes."""

    groups: tuple[tuple[int, ...], ...]
    bounds: tuple[Bound, ...]

    def covers(self, formation: Formation) -> bool:
        """Whether every group can still reach its shelters."""
        return all(
            tuple(formation[maze] for maze in group) in bound
            for group, bound in zip(self.groups, self.bounds, strict=True)
        )

    @deal.pre(is_covered)
    def of(self, formation: Formation) -> int:
        """The estimate for a covered formation."""
        return max(
            bound[tuple(formation[maze] for maze in group)]
            for group, bound in zip(self.groups, self.bounds, strict=True)
        )


def _bound_of_group(mazes: tuple[Maze, ...], group: tuple[int, ...]) -> Bound:
    return group_bound(tuple(mazes[maze] for maze in group))


def estimate_for(mazes: tuple[Maze, ...]) -> Estimate:
    """Bounds of every group of mazes."""
    size = min(GROUP_SIZE, len(mazes))
    groups = tuple(itertools.combinations(range(len(mazes)), size))
    bounds = tuple(_bound_of_group(mazes, group) for group in groups)
    return Estimate(groups, bounds)
