"""Process parallelism, a last resort: at most a cores-times speedup, so fix the algorithm first."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor

from config.settings import settings

type Task[Arg, Out] = Callable[[Arg], Out]


def pmap[Arg, Out](func: Task[Arg, Out], inputs: Iterable[Arg]) -> list[Out]:
    """Parallel map over processes (true parallelism for CPU-bound work); a last resort.

    `func` must be a top-level function in a solution module (lambdas/closures can't be pickled).
    Each worker gets several chunks, which balances uneven task costs; the sizing comes from `settings().parallel`.
    """
    tasks = list(inputs)
    chunks = _workers() * settings().parallel.chunks_per_worker
    chunksize = max(1, len(tasks) // chunks)
    return pmap_chunked(func, tasks, chunksize)


def pmap_chunked[Arg, Out](
    func: Task[Arg, Out],
    inputs: Iterable[Arg],
    chunksize: int,
) -> list[Out]:
    """Like pmap, with an explicit number of tasks per chunk."""
    with ProcessPoolExecutor(_workers()) as executor:
        return list(executor.map(func, inputs, chunksize=chunksize))


def _workers() -> int:
    return os.cpu_count() or settings().parallel.workers_when_cpu_count_unknown
