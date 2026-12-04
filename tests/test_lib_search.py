"""Unit and property tests for the search helpers in lib/: bfs, dijkstra, find_cycle."""

from __future__ import annotations

from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from operator import itemgetter

from hypothesis import given
from hypothesis import strategies as st

from lib import grid, search, sequences

MAZE = "#.S\n..#\nE.."
MAZE_PATH_LENGTH = 4
LINE_END = 6
LINE_GOAL = 3
RHO_TAIL = 2
RHO_LOOP = 3
RHO_LAST = RHO_TAIL + RHO_LOOP - 1
HUGE_TOTAL = 1_000_000_000_000
MAX_NODES = 8
MAX_TOTAL = 60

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
        return [near for near in grid.nbrs4(point) if self.cells.get(near, "#") != "#"]


def line_steps(node: int) -> list[int]:
    """Neighbours on the path graph 0 - 1 - ... - LINE_END."""
    return [near for near in (node - 1, node + 1) if 0 <= near <= LINE_END]


def rho_step(state: int) -> int:
    """0 -> 1 -> 2 -> 3 -> 4 -> 2: a tail of RHO_TAIL states, then a loop of RHO_LOOP."""
    return RHO_TAIL if state >= RHO_LAST else state + 1


def counted_rho_step(state: tuple[int, int]) -> tuple[int, int]:
    """rho_step on the first item while the second counts steps, so whole states never repeat."""
    position, steps_taken = state
    return rho_step(position), steps_taken + 1


def walk(successor: Sequence[int], total: int) -> int:
    """Brute force from state 0: apply the step `total` times."""
    state = 0
    for _ in range(total):
        state = successor[state]
    return state


def adjacency_of(size: int) -> st.SearchStrategy[Adjacency]:
    """One successor list per node 0..size-1."""
    node_ids = st.integers(0, size - 1)
    return st.lists(st.lists(node_ids, max_size=size), min_size=size, max_size=size)


node_counts = st.integers(min_value=1, max_value=MAX_NODES)
adjacency_lists = node_counts.flatmap(adjacency_of)
step_functions = st.lists(st.integers(0, MAX_NODES - 1), min_size=MAX_NODES, max_size=MAX_NODES)


class TestBfs:
    """Unweighted shortest distances."""

    def test_distances_on_a_line(self) -> None:
        """Distance from 0 to node n on a path graph is n."""
        assert search.bfs(0, line_steps) == {node: node for node in range(LINE_END + 1)}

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

    @given(adjacency_lists)
    def test_distances_obey_the_triangle_property(self, adjacency: Adjacency) -> None:
        """Every edge u -> v from a reached node reaches v, and d(v) <= d(u) + 1."""
        graph = Graph(dict(enumerate(adjacency)))
        distances = search.bfs(0, graph.successors)
        assert distances[0] == 0
        for node, distance in distances.items():
            assert all(distances[near] <= distance + 1 for near in graph.successors(node))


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

    @given(adjacency_lists)
    def test_unit_costs_match_bfs(self, adjacency: Adjacency) -> None:
        """With every edge costing 1, Dijkstra and BFS agree."""
        graph = Graph(dict(enumerate(adjacency)))
        assert search.dijkstra(0, graph.unit_steps) == search.bfs(0, graph.successors)


class TestFindCycle:
    """Cycle detection and the jump to a huge step count."""

    def test_returns_start_and_length(self) -> None:
        """0 -> 1 -> 2 -> 3 -> 4 -> 2: the cycle starts at step 2 and is 3 long."""
        assert sequences.find_cycle(0, rho_step) == (RHO_TAIL, RHO_LOOP)

    def test_key_identifies_states(self) -> None:
        """Whole states never repeat here; the key makes the loop visible."""
        assert sequences.find_cycle((0, 0), counted_rho_step, key=itemgetter(0)) == (RHO_TAIL, RHO_LOOP)

    def test_total_before_the_cycle(self) -> None:
        """A total reached before any repeat is the plain state after that many steps."""
        assert sequences.find_cycle(0, rho_step, total=1) == 1
        assert sequences.find_cycle(0, rho_step, total=RHO_LAST) == RHO_LAST

    def test_total_far_beyond_the_cycle(self) -> None:
        """A huge total is folded into the loop."""
        expected = RHO_TAIL + (HUGE_TOTAL - RHO_TAIL) % RHO_LOOP
        assert sequences.find_cycle(0, rho_step, total=HUGE_TOTAL) == expected

    def test_zero_total_is_the_start(self) -> None:
        """Zero steps leave the start state unchanged."""
        assert sequences.find_cycle(0, rho_step, total=0) == 0

    @given(step_functions, st.integers(min_value=1, max_value=MAX_TOTAL))
    def test_total_matches_brute_force(self, successor: list[int], total: int) -> None:
        """For any step function on a small domain, the jump equals stepping one by one."""
        assert sequences.find_cycle(0, successor.__getitem__, total=total) == walk(successor, total)
