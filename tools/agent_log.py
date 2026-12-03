"""Curated, publishable log of the Claude runs that solved a day.

Reads each run's session transcript (~/.claude/projects/<project>/<session>.jsonl) and keeps the
prompt, Claude's messages, every tool call (tool + target, lines written) and whether it succeeded.
File contents Claude read and tool outputs are dropped, so puzzle text and the input never leak.
Absolute paths are rewritten to `.` (project) and `~` (home).
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import TypedDict

from tools.common import ROOT

PROJECT_KEY = re.sub("[^A-Za-z0-9]", "-", str(ROOT))
TRANSCRIPTS = Path.home() / ".claude" / "projects" / PROJECT_KEY
PROMPT_CHARS = 1200
MESSAGE_CHARS = 1500
TARGET_CHARS = 160
ERROR_CHARS = 140
TARGET_KEYS = ("file_path", "command", "pattern", "path", "url")
LINE_KEYS = ("content", "new_string")
COMMAND_NOISE = re.compile(r"<local-command-caveat>.*?</local-command-caveat>|</?command-[a-z]+>", re.DOTALL)


class RunRecord(TypedDict):
    """One headless Claude run made by the daily runner."""

    part: int
    round: int
    role: str
    model: str
    session_id: str | None
    started_at: str
    cost_usd: float | None
    turns: int | None


def scrub(text: str) -> str:
    """Replace machine-specific absolute paths."""
    return text.replace(str(ROOT), ".").replace(str(Path.home()), "~")


def _clip(text: str, limit: int) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else f"{flat[:limit]}…"


def _tool_call(block: dict[str, object]) -> str:
    tool_input = block.get("input")
    arguments = tool_input if isinstance(tool_input, dict) else {}
    target = next((str(arguments[key]) for key in TARGET_KEYS if key in arguments), "")
    body = next((str(arguments[key]) for key in LINE_KEYS if key in arguments), "")
    written = body.count("\n") + 1 if body else 0
    suffix = f" (+{written} lines)" if written else ""
    return f"- `{block.get('name')}` {_clip(target, TARGET_CHARS)}{suffix}"


def _tool_outcome(block: dict[str, object]) -> str:
    if not block.get("is_error"):
        return "  - ok"
    output = block.get("content")
    text = output if isinstance(output, str) else json.dumps(output)
    first_line = text.strip().splitlines()[0] if text.strip() else "error"
    return f"  - error: {_clip(first_line, ERROR_CHARS)}"


def _block_lines(block: dict[str, object]) -> list[str]:
    kind = block.get("type")
    if kind == "text":
        return [_clip(str(block.get("text", "")), MESSAGE_CHARS)]
    if kind == "tool_use":
        return [_tool_call(block)]
    if kind == "tool_result":
        return [_tool_outcome(block)]
    return []


def _entry_lines(entry: dict[str, object]) -> list[str]:
    message = entry.get("message")
    payload = message.get("content") if isinstance(message, dict) else None
    if isinstance(payload, str):
        prompt = COMMAND_NOISE.sub(" ", payload).strip()
        return [f"**Prompt:** {_clip(prompt, PROMPT_CHARS)}"] if prompt else []
    blocks = payload if isinstance(payload, list) else []
    return [line for block in blocks if isinstance(block, dict) for line in _block_lines(block)]


def _within(entry: dict[str, object], started: dt.datetime, until: dt.datetime | None) -> bool:
    stamp = entry.get("timestamp")
    if not isinstance(stamp, str):
        return False
    moment = dt.datetime.fromisoformat(stamp)
    return moment >= started and (until is None or moment < until)


def _heading(run: RunRecord) -> str:
    where = f"Part {run['part']} · round {run['round']}"
    who = f"{run['role']} ({run['model']})"
    turns = "?" if run["turns"] is None else run["turns"]
    cost = "n/a" if run["cost_usd"] is None else f"${run['cost_usd']:.2f}"
    return f"## {where} · {who} · {turns} turns · {cost}"


def run_lines(run: RunRecord, until: dt.datetime | None = None) -> list[str]:
    """Markdown for one run (entries from its start until `until`): prompt, messages, tool calls."""
    heading = _heading(run)
    transcript = TRANSCRIPTS / f"{run['session_id']}.jsonl"
    if not run["session_id"] or not transcript.exists():
        return [heading, "", "_transcript not available_", ""]
    started = dt.datetime.fromisoformat(run["started_at"])
    lines = [heading, ""]
    for raw_line in transcript.read_text().splitlines():
        entry = json.loads(raw_line)
        if entry.get("type") in {"user", "assistant"} and _within(entry, started, until):
            lines.extend(_entry_lines(entry))
    lines.append("")
    return lines


def _next_start(runs: list[RunRecord], index: int) -> dt.datetime | None:
    session = runs[index]["session_id"]
    following = runs[index + 1 :]
    later = [run["started_at"] for run in following if run["session_id"] == session]
    return dt.datetime.fromisoformat(later[0]) if later else None


def render(day: int, runs: list[RunRecord]) -> str:
    """The whole AGENT_LOG.md for a day."""
    lines = [f"# Day {day} agent log", "", "Curated from the headless Claude Code sessions; file contents omitted.", ""]
    for index, run in enumerate(runs):
        lines.extend(run_lines(run, _next_start(runs, index)))
    return scrub("\n".join(lines))
