"""Timings of the lib/ helpers (pytest-benchmark), so a slowdown shows up as a number.

Off in the normal suite (`--benchmark-disable` in pyproject.toml runs each body once, as a plain test). Timed:
    uv run advent-of-code-test tests/lib/test_benchmarks.py --benchmark-enable --benchmark-only --no-cov
add `--benchmark-autosave` to keep the run under .benchmarks/ and `--benchmark-compare` to compare with the last.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from pytest_benchmark.fixture import BenchmarkFixture

from lib import grid, parsing, search, sequences

pytestmark = pytest.mark.performance

SIDE = 120
INTERVALS = 20_000
CYCLE_MODULUS = 5_000
STRIDE = 7


@dataclass(frozen=True)
class OpenField:
    """A square of open cells; every orthogonal step inside costs 1."""

    side: int

    def inside(self, point: grid.Point) -> bool:
        """Within the square."""
        row, col = point
        return 0 <= row < self.side and 0 <= col < self.side

    def steps(self, point: grid.Point) -> list[grid.Point]:
        """In-bounds orthogonal neighbours."""
        return [near for near in grid.neighbors4(point) if self.inside(near)]

    def weighted_steps(self, point: grid.Point) -> list[tuple[grid.Point, int]]:
        """The same neighbours, each at cost 1."""
        return [(near, 1) for near in self.steps(point)]


def counting_step(count: int) -> int:
    """Count modulo CYCLE_MODULUS."""
    return (count + 1) % CYCLE_MODULUS


def field_text() -> str:
    """A SIDE x SIDE grid of digits."""
    row = "".join(str(col % 10) for col in range(SIDE))
    return "\n".join(row for _ in range(SIDE))


def test_bfs(benchmark: BenchmarkFixture) -> None:
    """Every cell of an open square."""
    field = OpenField(SIDE)
    distances = benchmark(search.bfs, (0, 0), field.steps)
    assert len(distances) == SIDE * SIDE


def test_dijkstra(benchmark: BenchmarkFixture) -> None:
    """The same square with unit weights."""
    field = OpenField(SIDE)
    distances = benchmark(search.dijkstra, (0, 0), field.weighted_steps)
    assert distances[SIDE - 1, SIDE - 1] == 2 * (SIDE - 1)


def test_merge_intervals(benchmark: BenchmarkFixture) -> None:
    """Many overlapping intervals collapse into one."""
    intervals = [(start * STRIDE, start * STRIDE + STRIDE) for start in range(INTERVALS)]
    assert len(benchmark(sequences.merge_intervals, intervals)) == 1


def test_find_cycle(benchmark: BenchmarkFixture) -> None:
    """A long pure cycle."""
    assert benchmark(sequences.find_cycle, 0, counting_step) == (0, CYCLE_MODULUS)


def test_grid_parse(benchmark: BenchmarkFixture) -> None:
    """Parsing a square of text into cells."""
    _, height, width = benchmark(grid.grid, field_text())
    assert (height, width) == (SIDE, SIDE)


def test_ints(benchmark: BenchmarkFixture) -> None:
    """Pulling every integer out of the same text."""
    assert len(benchmark(parsing.ints, field_text())) == SIDE
