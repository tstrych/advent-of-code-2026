"""Low-level runner used by check and scale.

Prints one JSON line: {"ans": str, "seconds": float[, "note": str]}, or {"todo": true} when the part
(or, in diff mode, its brute force / generator) is not implemented yet.

run.py DAY PART FILE [--kw name=value ...] [--lines N] [--mode run|diff] [--cases N]
mode=diff: needs gen(rng)->text and bruteN(parsed) in solution/solve.py; FILE is ignored,
           runs --cases random small cases, reports the first mismatch.
"""

from __future__ import annotations

import argparse
import importlib
import json
import random
import time
from collections.abc import Callable
from enum import StrEnum
from types import ModuleType

from config.settings import settings
from lib.parsing import lines
from tools.common import input_dir, solution_module
from tools.runtime import allow_deep_recursion

type KwValue = int | float | str
type Solver = Callable[..., object]
type Generator = Callable[[random.Random], str]


class DiffVerdict(StrEnum):
    """The `ans` of a diff-mode run."""

    OK = "ok"
    MISMATCH = "MISMATCH"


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
    parser.add_argument("--lines", type=int, default=0, help="keep only the first N lines (0 = all)")
    parser.add_argument("--mode", default="run")
    parser.add_argument("--cases", type=int, default=settings().limits.diff_cases)
    return parser.parse_args()


def _emit(answer: str, elapsed: float, note: str = "") -> None:
    report: dict[str, str | float] = {"ans": answer, "seconds": elapsed}
    if note:
        report["note"] = note
    print(json.dumps(report))


def _emit_todo() -> None:
    print(json.dumps({"todo": True}))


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
    solution: ModuleType,
    solvers: tuple[Solver, Solver],
    text: str,
    kwargs: dict[str, KwValue],
) -> str:
    """Describe how the fast and brute answers differ on one input ("" when they agree)."""
    fast, brute = solvers
    fast_answer = fast(_parsed(solution, text), **kwargs)
    brute_answer = brute(_parsed(solution, text), **kwargs)
    if str(fast_answer) == str(brute_answer):
        return ""
    return f"fast={fast_answer} brute={brute_answer} input={text!r}"


def _run_diff(solution: ModuleType, part: int, kwargs: dict[str, KwValue], cases: int) -> None:
    brute_name = f"brute{part}"
    if not (hasattr(solution, brute_name) and hasattr(solution, "gen")):
        _emit_todo()
        return
    solvers: tuple[Solver, Solver] = (getattr(solution, f"part{part}"), getattr(solution, brute_name))
    generate: Generator = solution.gen
    rng = random.Random(settings().limits.diff_seed)
    started = time.perf_counter()
    for case in range(cases):
        mismatch = _mismatch(solution, solvers, generate(rng), kwargs)
        if mismatch:
            note = f"case {case}: {mismatch}"
            _emit(DiffVerdict.MISMATCH, 0, note[: settings().limits.note_max_chars])
            return
    _emit(DiffVerdict.OK, time.perf_counter() - started, f"{cases} cases")


def _run_file(solution: ModuleType, args: argparse.Namespace, kwargs: dict[str, KwValue]) -> None:
    text = (input_dir(args.day) / args.file).read_text()
    if args.lines:
        kept = "\n".join(lines(text)[: args.lines])
        text = f"{kept}\n"
    solve: Solver = getattr(solution, f"part{args.part}")
    started = time.perf_counter()
    answer = solve(_parsed(solution, text), **kwargs)
    _emit(str(answer), time.perf_counter() - started)


def main() -> None:
    """CLI entry point.

    The solution is imported as a real package module (installed editable by uv), so process-pool
    workers can re-import it. A part raising NotImplementedError is reported as {"todo": true}.
    """
    args = _parse_args()
    allow_deep_recursion(settings().limits.recursion_limit)
    solution = importlib.import_module(solution_module(args.day))
    kwargs = _parse_kwargs(args.kw)
    try:
        if args.mode == "diff":
            _run_diff(solution, args.part, kwargs, args.cases)
        else:
            _run_file(solution, args, kwargs)
    except NotImplementedError:
        _emit_todo()


if __name__ == "__main__":
    main()
