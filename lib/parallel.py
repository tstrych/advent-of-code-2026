"""Process parallelism, a last resort: at most a cores-times speedup, so fix the algorithm first."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor

_WORKERS_WHEN_CPU_COUNT_UNKNOWN = 4
_CHUNKS_PER_WORKER_FOR_BALANCE = 4

type Task[Arg, Out] = Callable[[Arg], Out]


def pmap[Arg, Out](
    func: Task[Arg, Out],
    inputs: Iterable[Arg],
    chunksize: int | None = None,
) -> list[Out]:
    """Parallel map over processes (true parallelism for CPU-bound work); a last resort.

    `func` must be a top-level function in a solution module (lambdas/closures can't be pickled).
    The default chunk size gives each worker several chunks, which balances uneven task costs.
    """
    tasks = list(inputs)
    workers = os.cpu_count() or _WORKERS_WHEN_CPU_COUNT_UNKNOWN
    chunk = chunksize or max(1, len(tasks) // (workers * _CHUNKS_PER_WORKER_FOR_BALANCE))
    with ProcessPoolExecutor(workers) as executor:
        return list(executor.map(func, tasks, chunksize=chunk))
