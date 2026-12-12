"""lib.parallel sizing: the worker count and chunk size pmap hands the process pool, seen through an inline pool."""

from __future__ import annotations

import operator
import os
from collections.abc import Callable, Iterable, Iterator

import pytest
from pydantic import Field

from lib import parallel
from lib.records import MutableRecord, Record

pytestmark = pytest.mark.unit

CORES = 6
CHUNK = 3
TASKS = 6
CHUNK_SHARES = ((2, 1), (6, 1), (9, 2))


def six_cores() -> int:
    """Stands in for os.cpu_count() on a six-core machine."""
    return CORES


def one_core() -> int:
    """Stands in for os.cpu_count() on a single-core machine."""
    return 1


class PoolRequests(MutableRecord):
    """Every worker count a pool was opened with and every chunk size its map was given."""

    workers: list[object] = Field(default_factory=list)
    chunk_sizes: list[int] = Field(default_factory=list)

    def open_pool(self, max_workers: object) -> InlinePool:
        """Stands in for ProcessPoolExecutor(max_workers): records the count, runs tasks in this process."""
        self.workers.append(max_workers)
        return InlinePool(requests=self)


class InlinePool(Record):
    """A process pool that maps in the calling process and reports its chunk sizes."""

    requests: PoolRequests

    def __enter__(self) -> InlinePool:
        """The pool itself."""
        return self

    def __exit__(self, *_exc_info: object) -> None:
        """Nothing to shut down."""

    def map[Arg, Out](
        self,
        func: Callable[[Arg], Out],
        inputs: Iterable[Arg],
        chunksize: int = 1,
    ) -> Iterator[Out]:
        """Record the chunk size (1 when none is given, as in the real pool) and apply func in order."""
        self.requests.chunk_sizes.append(chunksize)
        return (func(arg) for arg in inputs)


@pytest.fixture
def pool_requests(monkeypatch: pytest.MonkeyPatch) -> PoolRequests:
    """Route lib.parallel's process pool through a recording inline pool."""
    requests = PoolRequests()
    monkeypatch.setattr(parallel, "ProcessPoolExecutor", requests.open_pool)
    return requests


def test_a_worker_per_core_and_the_asked_chunk(
    monkeypatch: pytest.MonkeyPatch,
    pool_requests: PoolRequests,
) -> None:
    """On 6 cores pmap_chunked opens a 6-worker pool and maps in chunks of exactly the size asked for."""
    monkeypatch.setattr(os, "cpu_count", six_cores)
    flipped = parallel.pmap_chunked(operator.neg, range(TASKS), CHUNK)
    assert flipped == [0, -1, -2, -3, -4, -5]
    assert pool_requests.workers == [CORES]
    assert pool_requests.chunk_sizes == [CHUNK]


@pytest.mark.parametrize(("task_count", "chunk_size"), CHUNK_SHARES)
def test_pmap_chunks_are_whole_task_shares(
    monkeypatch: pytest.MonkeyPatch,
    pool_requests: PoolRequests,
    task_count: int,
    chunk_size: int,
) -> None:
    """One core, four chunks per worker: chunks hold task_count // 4 tasks, rounded down, never fewer than 1."""
    monkeypatch.setattr(os, "cpu_count", one_core)
    tasks = range(task_count)
    flipped = parallel.pmap(operator.neg, tasks)
    assert flipped == [-task for task in tasks]
    assert pool_requests.chunk_sizes == [chunk_size]
