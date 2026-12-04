"""Process parallelism, a last resort: at most a cores-times speedup, so fix the algorithm first."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor

from config.settings import settings

type Task[Arg, Out] = Callable[[Arg], Out]


def pmap[Arg, Out](
    func: Task[Arg, Out],
    inputs: Iterable[Arg],
    chunksize: int = 0,
) -> list[Out]:
    """Parallel map over processes (true parallelism for CPU-bound work); a last resort.

    `func` must be a top-level function in a solution module (lambdas/closures can't be pickled).
    The default chunk size (0 = automatic) gives each worker several chunks, which balances uneven task costs;
    the sizing comes from `settings().parallel`.
    """
    tasks = list(inputs)
    sizing = settings().parallel
    workers = os.cpu_count() or sizing.workers_when_cpu_count_unknown
    chunk = chunksize or max(1, len(tasks) // (workers * sizing.chunks_per_worker))
    with ProcessPoolExecutor(workers) as executor:
        return list(executor.map(func, tasks, chunksize=chunk))
