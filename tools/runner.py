"""Run one part of a day's solution in a subprocess, so the time budget is a hard limit."""

from __future__ import annotations

import json
import subprocess
from typing import TypedDict, Unpack

from config.settings import project_root, settings
from tools.runtime import python_executable


class RunResult(TypedDict, total=False):
    """One part's outcome, as printed by the low-level runner.

    {ans, seconds[, note]} on success, {todo} when the part raises NotImplementedError, {err} on a crash,
    {timeout} when killed. The keys are the JSON wire format printed by tools/verify/run.py.
    """

    ans: str
    seconds: float
    note: str
    todo: bool
    err: str
    timeout: bool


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
    """Run one part in a subprocess (so timeouts are hard).

    Returns {"ans": str, "seconds": float}, {"todo": True}, {"err": str} or {"timeout": True}.
    """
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
        return {"timeout": True}
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines() or ["?"]
        limits = settings().limits
        return {"err": " / ".join(tail[-limits.error_tail_lines :])[: limits.error_max_chars]}
    return _validated_run_result(json.loads(proc.stdout.strip().splitlines()[-1]))


def _validated_run_result(raw: object) -> RunResult:
    """Typed copy of the runner's JSON line; a malformed line becomes an `err` outcome."""
    if not isinstance(raw, dict):
        return {"err": f"runner printed {raw!r}, expected a JSON object"}
    if raw.get("todo") is True:
        return {"todo": True}
    answer = raw.get("ans")
    seconds = raw.get("seconds")
    if not isinstance(answer, str) or not isinstance(seconds, int | float):
        return {"err": f"runner printed {raw!r}, expected ans (string) and seconds (number), or todo"}
    outcome: RunResult = {"ans": answer, "seconds": float(seconds)}
    note = raw.get("note")
    if isinstance(note, str):
        outcome["note"] = note
    return outcome
