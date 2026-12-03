#!/usr/bin/env python3
"""Claude Code hooks. Silent on success; on failure prints ONE line to stderr + exit 2 (fed back to Claude).

post  (PostToolUse Edit|Write): if a days/dayNN/*.py or answers/example changed:
      lint (ruff, if installed) + examples only. Marks the day dirty.
stop  (Stop): for dirty days run the full check (examples + real input under the time
      budget + recorded answers). Blocks "done" up to MAX_BLOCKS times, then lets go.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".claude" / "state.json"
MAX_BLOCKS = 3


def state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"dirty": [], "blocks": 0}


def save(s: dict) -> None:
    STATE.write_text(json.dumps(s))


def run(cmd: list[str], timeout: int) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        return 1, f"{' '.join(cmd[1:3])} hook timeout"


def post(ev: dict) -> int:
    fp = ev.get("tool_input", {}).get("file_path", "")
    m = re.search(r"days/day(\d\d)/", fp)
    if not m:
        return 0
    day = int(m.group(1))
    s = state()
    if day not in s["dirty"]:
        s["dirty"].append(day)
    save(s)
    msgs = []
    if fp.endswith(".py") and shutil.which("ruff"):
        rc, out = run(["ruff", "check", "-q", "--select", "F,E9,B", "--output-format", "concise", fp], 20)
        if rc:
            msgs.append(out.replace(str(ROOT) + "/", "")[:600])
    rc, out = run([sys.executable, "-m", "tools.check", str(day), "--examples"], 60)
    if rc:
        msgs.append(out)
    if msgs:
        print("\n".join(msgs), file=sys.stderr)
        return 2
    return 0


def stop(ev: dict) -> int:
    s = state()
    if not s["dirty"]:
        return 0
    rc, out = run([sys.executable, "-m", "tools.check", *map(str, s["dirty"])], 300)
    if rc == 0:
        save({"dirty": [], "blocks": 0})
        return 0
    s["blocks"] += 1
    if s["blocks"] > MAX_BLOCKS:
        save({"dirty": [], "blocks": 0})
        return 0  # give up blocking; Claude should report the failure honestly
    save(s)
    print(
        f"Not done — check failed (attempt {s['blocks']}/{MAX_BLOCKS}):\n{out}\n"
        "If SLOW: change the algorithm (see CLAUDE.md escape routes), don't micro-optimise.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    ev = json.loads(sys.stdin.read() or "{}")
    sys.exit({"post": post, "stop": stop}[sys.argv[1]](ev))
