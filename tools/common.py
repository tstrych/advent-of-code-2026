"""Shared plumbing for tools/*.py

`DEFAULT_TIMEOUT` is the hard budget in seconds per part on the real input. Errors keep the last
`ERROR_TAIL_LINES` traceback lines (the exception and the line that raised): enough to fix, cheap on tokens.
answers.json maps each input file to its expected answers per part:
{"example1.txt": {"p1": ..., "p2": ...}, "input.txt": {...}}.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import TypedDict, Unpack

ROOT = Path(__file__).resolve().parent.parent
DAYS = ROOT / "days"
DEFAULT_TIMEOUT = 60.0
ANSWERS_FILE = "answers.json"
EMAILS_DIR = "emails"
ANSWER_TYPES = (str, int, type(None))
ERROR_TAIL_LINES = 3
ERROR_MAX_CHARS = 300

type Answer = str | int | None
type PartAnswers = dict[str, Answer]
type Answers = dict[str, PartAnswers]


class RunResult(TypedDict, total=False):
    """One part's outcome: {ans, seconds[, note]} on success, {err} on a crash, {timeout} when killed.

    The keys are the JSON wire format printed by tools/verify/run.py.
    """

    ans: str | None
    seconds: float
    note: str
    err: str
    timeout: bool


class AnswersFormatError(ValueError):
    """answers.json does not have the shape {file: {part: answer}}."""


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
    """Expected answers per file and part (empty when the day has none yet); checks the JSON shape."""
    answers_path = output_dir(day) / ANSWERS_FILE
    if not answers_path.exists():
        return {}
    raw = json.loads(answers_path.read_text())
    if not isinstance(raw, dict):
        raise AnswersFormatError(f"{answers_path}: expected an object of files, got {raw!r}")
    answers: Answers = {}
    for filename, parts in raw.items():
        if not isinstance(parts, dict):
            raise AnswersFormatError(f"{answers_path}: {filename} should map parts to answers, got {parts!r}")
        typed_parts: PartAnswers = {part: answer for part, answer in parts.items() if isinstance(answer, ANSWER_TYPES)}
        if len(typed_parts) != len(parts):
            raise AnswersFormatError(f"{answers_path}: {filename} answers must be strings, integers or null")
        answers[str(filename)] = typed_parts
    return answers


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

    Returns {"ans": str|None, "seconds": float} or {"err": str} or {"timeout": True}.
    """
    mode = options.get("mode", "run")
    cmd = [sys.executable, "-m", "tools.verify.run", str(day), str(part), filename, "--mode", mode]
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
    return _validated_run_result(json.loads(proc.stdout.strip().splitlines()[-1]))


def _validated_run_result(raw: object) -> RunResult:
    """Typed copy of the runner's JSON line; a malformed line becomes an `err` outcome."""
    if not isinstance(raw, dict):
        return {"err": f"runner printed {raw!r}, expected a JSON object"}
    answer = raw.get("ans")
    seconds = raw.get("seconds")
    answer_ok = answer is None or isinstance(answer, str)
    if not answer_ok or not isinstance(seconds, int | float):
        return {"err": f"runner printed {raw!r}, expected ans (string or null) and seconds (number)"}
    outcome: RunResult = {"ans": answer, "seconds": float(seconds)}
    note = raw.get("note")
    if isinstance(note, str):
        outcome["note"] = note
    return outcome
