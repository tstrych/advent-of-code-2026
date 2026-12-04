"""Low-level runner (used by check/scale). Prints one JSON line {"ans": str|None, "seconds": float[, "note": str]}.

run.py DAY PART FILE [--kw name=value ...] [--lines N] [--mode run|diff] [--cases N]
mode=diff: needs gen(rng)->text and bruteN(parsed) in solution/solve.py; FILE is ignored,
           runs --cases random small cases, reports the first mismatch.
"""

from __future__ import annotations

import argparse
import importlib
import json
import random
import sys
import time
from collections.abc import Callable
from types import ModuleType

from tools.common import input_dir, solution_module

RECURSION_LIMIT_FOR_DEEP_MEMOISED_RECURSION = 100_000
DEFAULT_DIFF_CASES = 200
REPRODUCIBLE_DIFF_SEED = 1
NOTE_MAX_CHARS = 400

sys.setrecursionlimit(RECURSION_LIMIT_FOR_DEEP_MEMOISED_RECURSION)

type KwValue = int | float | str
type Solver = Callable[..., object]
type Generator = Callable[[random.Random], str]


def _coerce(raw: str) -> KwValue:
    """'1e9' -> 1000000000, '0.5' -> 0.5, anything non-numeric stays a string."""
    try:
        number = float(raw)
    except ValueError:
        return raw
    return int(number) if number.is_integer() else number


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("day", type=int)
    parser.add_argument("part", type=int)
    parser.add_argument("file")
    parser.add_argument("--kw", action="append", default=[])
    parser.add_argument("--lines", type=int)
    parser.add_argument("--mode", default="run")
    parser.add_argument("--cases", type=int, default=DEFAULT_DIFF_CASES)
    return parser.parse_args()


def _emit(answer: str | None, elapsed: float, note: str | None = None) -> None:
    report: dict[str, str | float | None] = {"ans": answer, "seconds": elapsed}
    if note is not None:
        report["note"] = note
    print(json.dumps(report))


def _parsed(solution: ModuleType, text: str) -> object:
    parse: Callable[[str], object] = solution.parse
    return parse(text)


def _parse_kwargs(pairs: list[str]) -> dict[str, KwValue]:
    """['steps=1e9', 'name=x'] -> {'steps': 1000000000, 'name': 'x'}."""
    kwargs: dict[str, KwValue] = {}
    for pair in pairs:
        name, raw = pair.split("=", 1)
        kwargs[name] = _coerce(raw)
    return kwargs


def _mismatch(
    solution: ModuleType, solvers: tuple[Solver, Solver], text: str, kwargs: dict[str, KwValue]
) -> str | None:
    """Describe how the fast and brute answers differ on one input, or None when they agree."""
    fast, brute = solvers
    fast_answer = fast(_parsed(solution, text), **kwargs)
    brute_answer = brute(_parsed(solution, text), **kwargs)
    if str(fast_answer) == str(brute_answer):
        return None
    return f"fast={fast_answer} brute={brute_answer} input={text!r}"


def _run_diff(solution: ModuleType, part: int, kwargs: dict[str, KwValue], cases: int) -> None:
    fast: Solver = getattr(solution, f"part{part}")
    brute: Solver | None = getattr(solution, f"brute{part}", None)
    generate: Generator | None = getattr(solution, "gen", None)
    if brute is None or generate is None:
        _emit(None, 0, f"no gen/brute{part}")
        return
    rng = random.Random(REPRODUCIBLE_DIFF_SEED)
    started = time.perf_counter()
    for case in range(cases):
        mismatch = _mismatch(solution, (fast, brute), generate(rng), kwargs)
        if mismatch is not None:
            _emit("MISMATCH", 0, f"case {case}: {mismatch}"[:NOTE_MAX_CHARS])
            return
    _emit("ok", time.perf_counter() - started, f"{cases} cases")


def _run_file(solution: ModuleType, args: argparse.Namespace, kwargs: dict[str, KwValue]) -> None:
    text = (input_dir(args.day) / args.file).read_text()
    if args.lines:
        kept = "\n".join(text.strip("\n").split("\n")[: args.lines])
        text = f"{kept}\n"
    solve: Solver = getattr(solution, f"part{args.part}")
    started = time.perf_counter()
    answer = solve(_parsed(solution, text), **kwargs)
    elapsed = time.perf_counter() - started
    _emit(None if answer is None else str(answer), elapsed)


def main() -> None:
    """CLI entry point.

    The solution is imported as a real package module (installed editable by uv), so process-pool
    workers can re-import it.
    """
    args = _parse_args()
    solution = importlib.import_module(solution_module(args.day))
    kwargs = _parse_kwargs(args.kw)
    if args.mode == "diff":
        _run_diff(solution, args.part, kwargs, args.cases)
    else:
        _run_file(solution, args, kwargs)


if __name__ == "__main__":
    main()
