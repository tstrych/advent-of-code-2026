"""Unit and property tests for the search helpers in lib/: bfs, dijkstra (sequences live in test_sequences.py)."""

from __future__ import annotations

from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass

import pytest
from hypothesis import given
from hypothesis import strategies as st

from lib import grid, search

MAZE = "#.S\n..#\nE.."
MAZE_PATH_LENGTH = 4
LINE_END = 6
LINE_GOAL = 3
MAX_NODES = 8

type Steps[Node] = Sequence[tuple[Node, int]]
type Adjacency = list[list[int]]


@dataclass(frozen=True)
class Graph[Node: Hashable]:
    """A directed graph given by its adjacency lists."""

    edges: Mapping[Node, Sequence[Node]]

    def successors(self, node: Node) -> Sequence[Node]:
        """Nodes one unweighted step away."""
        return self.edges.get(node, ())

    def unit_steps(self, node: Node) -> list[tuple[Node, int]]:
        """The same edges, each costing 1."""
        return [(following, 1) for following in self.successors(node)]


@dataclass(frozen=True)
class WeightedGraph[Node: Hashable]:
    """A directed graph whose edges carry costs."""

    edges: Mapping[Node, Steps[Node]]

    def steps(self, node: Node) -> Steps[Node]:
        """(next node, cost) pairs."""
        return self.edges.get(node, ())


@dataclass(frozen=True)
class Maze:
    """Open cells of a parsed grid; `#` is a wall."""

    cells: Mapping[grid.Point, str]

    def open_neighbours(self, point: grid.Point) -> list[grid.Point]:
        """In-bounds, non-wall orthogonal neighbours."""
        return [near for near in grid.neighbors4(point) if self.cells.get(near, "#") != "#"]


def line_steps(node: int) -> list[int]:
    """Neighbours on the path graph 0 - 1 - ... - LINE_END."""
    return [near for near in (node - 1, node + 1) if 0 <= near <= LINE_END]


def adjacency_of(size: int) -> st.SearchStrategy[Adjacency]:
    """One successor list per node 0..size-1."""
    node_ids = st.integers(0, size - 1)
    return st.lists(st.lists(node_ids, max_size=size), min_size=size, max_size=size)


node_counts = st.integers(min_value=1, max_value=MAX_NODES)
adjacency_lists = node_counts.flatmap(adjacency_of)


@pytest.mark.unit
class TestBfs:
    """Unweighted shortest distances."""

    def test_distances_on_a_line(self) -> None:
        """Distance from 0 to node n on a path graph is n."""
        assert search.bfs(0, line_steps) == {node: node for node in range(LINE_END + 1)}

    def test_never_goal_explores_everything(self) -> None:
        """The default goal is never reached."""
        assert not search.never(LINE_GOAL)

    def test_goal_stops_early(self) -> None:
        """Nodes beyond the goal's frontier are never discovered."""
        distances = search.bfs(0, line_steps, goal=lambda node: node == LINE_GOAL)
        assert distances[LINE_GOAL] == LINE_GOAL
        assert LINE_END not in distances

    def test_maze_shortest_path(self) -> None:
        """S to E around the walls."""
        cells, _, _ = grid.grid(MAZE)
        start = grid.grid_find(cells, "S")[0]
        end = grid.grid_find(cells, "E")[0]
        assert search.bfs(start, Maze(cells).open_neighbours)[end] == MAZE_PATH_LENGTH


@pytest.mark.unit
class TestDijkstra:
    """Weighted shortest distances."""

    edges = WeightedGraph(
        {
            0: ((1, 7), (2, 2)),
            2: ((1, 3),),
            1: ((3, 1),),
        },
    )

    def test_cheaper_detour_wins(self) -> None:
        """0 -> 2 -> 1 (cost 5) beats 0 -> 1 (cost 7)."""
        expected = {
            0: 0,
            1: 5,
            2: 2,
            3: 6,
        }
        assert search.dijkstra(0, self.edges.steps) == expected

    def test_goal_stops_early(self) -> None:
        """Popping the goal returns before the rest of the graph is settled."""
        distances = search.dijkstra(0, self.edges.steps, goal=lambda node: node == 2)
        assert distances[2] == 2
        assert 3 not in distances

    def test_states_need_not_be_orderable(self) -> None:
        """Equal costs never fall back to comparing the (complex, unorderable) states."""
        plane = WeightedGraph({0j: ((1j, 1), (-1j, 1))})
        assert search.dijkstra(0j, plane.steps) == {0j: 0, 1j: 1, -1j: 1}


@pytest.mark.property
class TestSearchProperties:
    """Invariants of BFS and Dijkstra over generated graphs."""

    @given(adjacency_lists)
    def test_distances_obey_the_triangle_property(self, adjacency: Adjacency) -> None:
        """Every edge u -> v from a reached node reaches v, and d(v) <= d(u) + 1."""
        graph = Graph(dict(enumerate(adjacency)))
        distances = search.bfs(0, graph.successors)
        assert distances[0] == 0
        for node, distance in distances.items():
            assert all(distances[near] <= distance + 1 for near in graph.successors(node))

    @given(adjacency_lists)
    def test_unit_costs_match_bfs(self, adjacency: Adjacency) -> None:
        """With every edge costing 1, Dijkstra and BFS agree."""
        graph = Graph(dict(enumerate(adjacency)))
        assert search.dijkstra(0, graph.unit_steps) == search.bfs(0, graph.successors)


@pytest.mark.contract
def test_distances_must_be_a_mapping() -> None:
    """A result that is not a mapping of distances breaks the bfs / dijkstra postcondition."""
    assert not search.starts_at_zero("start", result=[0])
