"""Shared plumbing for tools/*.py"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import TypedDict, Unpack, cast

ROOT = Path(__file__).resolve().parent.parent
DAYS = ROOT / "days"
DEFAULT_TIMEOUT = 60.0  # seconds per part on the real input — the hard budget
ANSWERS_FILE = "answers.json"
ERROR_TAIL_LINES = 3  # last traceback line + the line that raised: enough to fix, cheap on tokens
ERROR_MAX_CHARS = 300

type Answer = str | int | None
type Answers = dict[str, dict[str, Answer]]  # {"example1.txt": {"p1": ..., "p2": ...}, "input.txt": {...}}


# One part's outcome: {ans, t[, note]} on success, {err} on a crash, {timeout} when killed.
# The keys are the JSON wire format printed by tools/run.py, so `t` must stay terse.
RunResult = TypedDict(  # noqa: UP013 -- class syntax would make `t` an attribute, which WPS111 rejects as too short
    "RunResult",
    {"ans": str | None, "t": float, "note": str, "err": str, "timeout": bool},
    total=False,
)


class RunOptions(TypedDict, total=False):
    """Optional knobs of run_part: keyword assignments, input truncation, run|diff mode."""

    kw: list[str] | None
    lines: int | None
    mode: str


def day_dir(day: int | str) -> Path:
    """Folder of one day, e.g. days/day05 (holds input/, solution/, output/)."""
    return DAYS / f"day{int(day):02d}"


def input_dir(day: int | str) -> Path:
    """Private puzzle material: puzzle.md, input.txt, example*.txt (git-ignored)."""
    return day_dir(day) / "input"


def solution_dir(day: int | str) -> Path:
    """The day's Python package: solve.py (parse/part1/part2) plus any helper modules."""
    return day_dir(day) / "solution"


def output_dir(day: int | str) -> Path:
    """What the agents and tools produced: PLAN.md, AGENT_LOG.md, answers, attempts, emails/."""
    return day_dir(day) / "output"


def solution_module(day: int | str, name: str = "solve") -> str:
    """Import path of a module in the day's solution package."""
    return f"days.day{int(day):02d}.solution.{name}"


def load_answers(day: int | str) -> Answers:
    """Expected answers per file and part (empty when the day has none yet)."""
    answers_path = output_dir(day) / ANSWERS_FILE
    if not answers_path.exists():
        return {}
    return cast(Answers, json.loads(answers_path.read_text()))


def save_answers(day: int | str, answers: Answers) -> None:
    """Write answers.json (pretty, trailing newline)."""
    serialized = json.dumps(answers, indent=2)
    output_dir(day).mkdir(parents=True, exist_ok=True)
    (output_dir(day) / ANSWERS_FILE).write_text(f"{serialized}\n")


def run_part(
    day: int | str,
    part: int,
    filename: str,
    timeout: float,
    **options: Unpack[RunOptions],
) -> RunResult:
    """Run one part in a subprocess (so timeouts are hard).

    Returns {"ans": str|None, "t": float} or {"err": str} or {"timeout": True}.
    """
    mode = options.get("mode", "run")
    cmd = [sys.executable, "-m", "tools.run", str(day), str(part), filename, "--mode", mode]
    for assignment in options.get("kw") or []:
        cmd.extend(("--kw", assignment))
    lines = options.get("lines")
    if lines:
        cmd.extend(("--lines", str(lines)))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT, check=False)
    except subprocess.TimeoutExpired:
        return {"timeout": True}
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines() or ["?"]
        return {"err": " / ".join(tail[-ERROR_TAIL_LINES:])[:ERROR_MAX_CHARS]}
    return cast(RunResult, json.loads(proc.stdout.strip().splitlines()[-1]))
