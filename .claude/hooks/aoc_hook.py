"""Claude Code hooks. Silent on success; on failure one compact stderr message + exit 2 (fed back to Claude).

post  (PostToolUse Edit|Write): for an edited days/dayNN/* file, mark the day dirty; for a .py file run
      `ruff format` + `ruff check --fix` silently, then report what ruff still finds and failing examples.
stop  (Stop): for dirty days run the full check (examples + real input under the time budget + recorded
      answers) and the quality gate (`tools.quality days/dayNN`: ruff, mypy --strict, wemake).
      Blocks "done" up to MAX_BLOCKS times, then lets go so Claude can report the failure honestly.

Run as: uv run --project "$CLAUDE_PROJECT_DIR" "$CLAUDE_PROJECT_DIR"/.claude/hooks/aoc_hook.py post|stop
(hook event JSON on stdin).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE_PATH = ROOT / ".claude" / "state.json"
MAX_BLOCKS = 3
BLOCK = 2
RUFF_TIMEOUT_S = 20
EXAMPLES_TIMEOUT_S = 60
CHECK_TIMEOUT_S = 200
QUALITY_TIMEOUT_S = 100
RUFF_REPORT_CHARS = 600
DAY_FILE = re.compile(r"days/day(\d\d)/")
DAY_DIR = "days/day{0:02d}"
SLOW_HINT = "If SLOW: change the algorithm (see CLAUDE.md escape routes), don't micro-optimise."
QUALITY_HINT = "Quality: fix the reported lines properly (types, names, constants, small functions)."


@dataclass
class HookState:
    """Days edited since the last clean Stop, and how often Stop was blocked for them."""

    dirty: list[int] = field(default_factory=list)
    blocks: int = 0

    @classmethod
    def load(cls) -> HookState:
        """Read .claude/state.json (fresh state if missing)."""
        if not STATE_PATH.exists():
            return cls()
        stored = json.loads(STATE_PATH.read_text())
        dirty_days = [int(day) for day in stored["dirty"]]
        return cls(dirty=dirty_days, blocks=int(stored["blocks"]))

    def save(self) -> None:
        """Write .claude/state.json."""
        STATE_PATH.write_text(json.dumps({"dirty": self.dirty, "blocks": self.blocks}))


def run(command: list[str], timeout: int) -> tuple[int, str]:
    """Run in the project root; return (exit code, combined output)."""
    try:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        step = " ".join(command[1:3])
        return 1, f"{step} hook timeout"
    return completed.returncode, (completed.stdout + completed.stderr).strip()


def edited_file(event: dict[str, object]) -> str:
    """The file_path of an Edit/Write tool call ("" if none)."""
    tool_input = event.get("tool_input")
    if isinstance(tool_input, dict):
        return str(tool_input.get("file_path", ""))
    return ""


def ruff_report(file_path: str) -> str:
    """Format + auto-fix the file silently; return what ruff still reports ("" if clean or no ruff)."""
    ruff = shutil.which("ruff")
    if ruff is None:
        return ""
    run([ruff, "format", "-q", file_path], RUFF_TIMEOUT_S)
    run([ruff, "check", "-q", "--fix", file_path], RUFF_TIMEOUT_S)
    exit_code, output = run([ruff, "check", "-q", "--output-format", "concise", file_path], RUFF_TIMEOUT_S)
    if exit_code == 0:
        return ""
    return output.replace(f"{ROOT}/", "")[:RUFF_REPORT_CHARS]


def post(event: dict[str, object]) -> int:
    """PostToolUse: lint the edited day file and run that day's examples."""
    file_path = edited_file(event)
    day_match = DAY_FILE.search(file_path)
    if not day_match:
        return 0
    day = int(day_match.group(1))
    state = HookState.load()
    if day not in state.dirty:
        state.dirty.append(day)
    state.save()
    problems = [ruff_report(file_path)] if file_path.endswith(".py") else []
    exit_code, output = run([sys.executable, "-m", "tools.check", str(day), "--examples"], EXAMPLES_TIMEOUT_S)
    if exit_code:
        problems.append(output)
    report = "\n".join(problem for problem in problems if problem)
    if not report:
        return 0
    print(report, file=sys.stderr)
    return BLOCK


def stop_problems(days: list[int]) -> list[str]:
    """Failures of the full check and the quality gate for these days (empty when both are clean)."""
    problems: list[str] = []
    check_command = [sys.executable, "-m", "tools.check", *map(str, days)]
    check_code, check_output = run(check_command, CHECK_TIMEOUT_S)
    if check_code:
        problems.extend((check_output, SLOW_HINT))
    day_paths = [DAY_DIR.format(day) for day in days]
    quality_code, quality_output = run([sys.executable, "-m", "tools.quality", *day_paths], QUALITY_TIMEOUT_S)
    if quality_code:
        problems.extend((quality_output, QUALITY_HINT))
    return problems


def stop(event: dict[str, object]) -> int:
    """Stop: block "done" while a dirty day fails its check or quality gate (at most MAX_BLOCKS times)."""
    state = HookState.load()
    if not state.dirty:
        return 0
    problems = stop_problems(state.dirty)
    state.blocks += 1
    if not problems or state.blocks > MAX_BLOCKS:
        HookState().save()
        return 0
    state.save()
    print(f"Not done — check/quality failed (attempt {state.blocks}/{MAX_BLOCKS}):", file=sys.stderr)
    print("\n".join(problems), file=sys.stderr)
    return BLOCK


def main(stage: str) -> int:
    """Dispatch `post` or `stop` with the hook event JSON from stdin."""
    event: dict[str, object] = json.loads(sys.stdin.read() or "{}")
    if stage == "post":
        return post(event)
    return stop(event)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
