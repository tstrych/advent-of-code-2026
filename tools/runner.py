"""Run one part of a day's solution in a subprocess, so the time budget is a hard limit."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import TypedDict, Unpack

from config.settings import project_root, settings
from tools.runtime import python_executable


@dataclass(frozen=True)
class Answered:
    """The part returned an answer after `seconds`; `note` is the runner's remark (diff mode), often empty."""

    ans: str
    seconds: float
    note: str = ""


@dataclass(frozen=True)
class Todo:
    """The part raised NotImplementedError."""


@dataclass(frozen=True)
class Crashed:
    """The part (or the runner) failed; `err` is the tail of its stderr or what was wrong with its output."""

    err: str


@dataclass(frozen=True)
class TimedOut:
    """The part was killed at the time limit."""


type RunResult = Answered | Todo | Crashed | TimedOut


class RunOptions(TypedDict, total=False):
    """Optional knobs of run_part: keyword assignments, input truncation, run|diff mode."""

    kw: list[str]
    lines: int
    mode: str


def run_part(
    day: int | str,
    part: int,
    filename: str,
    timeout: float,
    **options: Unpack[RunOptions],
) -> RunResult:
    """Run one part in a subprocess (so timeouts are hard)."""
    mode = options.get("mode", "run")
    cmd = [python_executable(), "-m", "tools.verify.run", str(day), str(part), filename, "--mode", mode]
    for assignment in options.get("kw", []):
        cmd.extend(("--kw", assignment))
    lines = options.get("lines")
    if lines:
        cmd.extend(("--lines", str(lines)))
    root = project_root()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=root, check=False)
    except subprocess.TimeoutExpired:
        return TimedOut()
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines() or ["?"]
        limits = settings().limits
        return Crashed(" / ".join(tail[-limits.error_tail_lines :])[: limits.error_max_chars])
    return _validated_run_result(proc.stdout)


def _validated_run_result(stdout: str) -> RunResult:
    """The outcome in the runner's last JSON line (tools/verify/run.py's wire format); malformed means Crashed."""
    raw: object = json.loads(stdout.strip().splitlines()[-1])
    if not isinstance(raw, dict):
        return Crashed(f"runner printed {raw!r}, expected a JSON object")
    if raw.get("todo") is True:
        return Todo()
    answer = raw.get("ans")
    seconds = raw.get("seconds")
    if not isinstance(answer, str) or not isinstance(seconds, int | float):
        return Crashed(f"runner printed {raw!r}, expected ans (string) and seconds (number), or todo")
    note = raw.get("note")
    return Answered(answer, float(seconds), note if isinstance(note, str) else "")
