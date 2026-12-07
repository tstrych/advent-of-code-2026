"""Low-level runner used by check and scale.

Prints one JSON line in the wire format of tools/runner/wire.py: {"ans": str, "seconds": float} in run mode,
{"diff": "agreed"|"mismatch", ...} in diff mode, or {"todo": true} when the part (or, in diff mode, its brute
force / generator) is not implemented yet.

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
from collections.abc import Callable, Mapping
from types import ModuleType

from config.settings import settings
from lib.parsing import lines
from tools.answers import Part
from tools.day_files import input_dir
from tools.runner.launch import FirstLines, WholeInput, solution_module
from tools.runner.wire import DiffVerdict, Mode
from tools.runtime import allow_deep_recursion

type KwValue = int | float | str
type Solver = Callable[..., object]
type CaseGenerator = Callable[[random.Random], str]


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
    parser.add_argument("part", type=Part.from_text)
    parser.add_argument("file")
    parser.add_argument("--kw", action="append", default=[])
    parser.add_argument("--lines", type=FirstLines.from_text, default=WholeInput(), help="keep only the first N lines")
    parser.add_argument("--mode", type=Mode, choices=list(Mode), default=Mode.RUN)
    parser.add_argument("--cases", type=int, default=settings().limits.diff_cases)
    return parser.parse_args()


def _emit(report: Mapping[str, str | float]) -> None:
    """Print the runner's one JSON line."""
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


def _answers(
    solution: ModuleType,
    solvers: tuple[Solver, Solver],
    text: str,
    kwargs: dict[str, KwValue],
) -> tuple[str, str]:
    """The fast and the brute-force answer on one input, as text."""
    fast, brute = solvers
    fast_answer = fast(_parsed(solution, text), **kwargs)
    brute_answer = brute(_parsed(solution, text), **kwargs)
    return str(fast_answer), str(brute_answer)


def _mismatch_note(case: int, answers: tuple[str, str], text: str) -> str:
    """Which case disagreed, both answers and the input, cut to the note limit."""
    fast_answer, brute_answer = answers
    note = f"case {case}: fast={fast_answer} brute={brute_answer} input={text!r}"
    return note[: settings().limits.note_max_chars]


def _run_diff(solution: ModuleType, part: Part, kwargs: dict[str, KwValue], cases: int) -> None:
    brute_name = f"brute{part}"
    if not (hasattr(solution, brute_name) and hasattr(solution, "gen")):
        _emit({"todo": True})
        return
    solvers: tuple[Solver, Solver] = (getattr(solution, f"part{part}"), getattr(solution, brute_name))
    generate: CaseGenerator = solution.gen
    rng = random.Random(settings().limits.diff_seed)
    started = time.perf_counter()
    for case in range(cases):
        text = generate(rng)
        answers = _answers(solution, solvers, text, kwargs)
        if answers[0] != answers[1]:
            _emit({"diff": DiffVerdict.MISMATCH, "note": _mismatch_note(case, answers, text)})
            return
    _emit({"diff": DiffVerdict.AGREED, "cases": cases, "seconds": time.perf_counter() - started})


def _shown(text: str, shown: WholeInput | FirstLines) -> str:
    """The whole text, or its first lines (advent-of-code-measure-scaling --lines)."""
    match shown:
        case FirstLines(count=count):
            kept = "\n".join(lines(text)[:count])
            return f"{kept}\n"
        case WholeInput():
            return text


def _run_file(solution: ModuleType, args: argparse.Namespace, kwargs: dict[str, KwValue]) -> None:
    text = _shown((input_dir(args.day) / args.file).read_text(), args.lines)
    solve: Solver = getattr(solution, f"part{args.part}")
    started = time.perf_counter()
    answer = solve(_parsed(solution, text), **kwargs)
    _emit({"ans": str(answer), "seconds": time.perf_counter() - started})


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
        if args.mode is Mode.DIFF:
            _run_diff(solution, args.part, kwargs, args.cases)
        else:
            _run_file(solution, args, kwargs)
    except NotImplementedError:
        _emit({"todo": True})


if __name__ == "__main__":
    main()
