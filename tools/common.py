"""Shared plumbing for tools/*.py"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAYS = ROOT / "days"
DEFAULT_TIMEOUT = 60.0  # seconds per part on the real input — the hard budget


def day_dir(day: int | str) -> Path:
    return DAYS / f"day{int(day):02d}"


def load_answers(day) -> dict:
    p = day_dir(day) / "answers.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_answers(day, data: dict) -> None:
    (day_dir(day) / "answers.json").write_text(json.dumps(data, indent=2) + "\n")


def run_part(
    day, part: int, file: str, timeout: float, kw: list[str] | None = None, lines: int | None = None, mode: str = "run"
) -> dict:
    """Run one part in a subprocess (so timeouts are hard). Returns
    {"ans": str|None, "t": float} or {"err": str} or {"timeout": True}."""
    cmd = [sys.executable, "-m", "tools.run", str(day), str(part), file, "--mode", mode]
    for k in kw or []:
        cmd += ["--kw", k]
    if lines:
        cmd += ["--lines", str(lines)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    except subprocess.TimeoutExpired:
        return {"timeout": True}
    if p.returncode != 0:
        tail = p.stderr.strip().splitlines() or ["?"]
        # last traceback line + the line that raised: enough to fix, cheap on tokens
        return {"err": " / ".join(tail[-3:])[:300]}
    return json.loads(p.stdout.strip().splitlines()[-1])
