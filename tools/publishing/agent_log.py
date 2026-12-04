"""Curated, publishable log of the Claude runs that solved a day.

Reads each run's session transcript (~/.claude/projects/<project>/<session>.jsonl) and keeps the
prompt, Claude's messages, every tool call (tool + target, lines written) and whether it succeeded.
File contents Claude read and tool outputs are dropped, so puzzle text and the input never leak.
Absolute paths are rewritten to `.` (project) and `~` (home).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import TypedDict

from config.settings import project_root
from tools.publishing import transcripts


class RunRecord(TypedDict):
    """One headless Claude run made by the daily runner; `part` 0 is the day's test phase."""

    part: int
    round: int
    role: str
    model: str
    session_id: str
    started_at: str
    cost_usd: float
    turns: int


def scrub(text: str) -> str:
    """Replace machine-specific absolute paths."""
    without_project = text.replace(str(project_root()), ".")
    return without_project.replace(str(Path.home()), "~")


def _within(entry: dict[str, object], started: dt.datetime, until: dt.datetime) -> bool:
    stamp = entry.get("timestamp")
    if not isinstance(stamp, str):
        return False
    return started <= dt.datetime.fromisoformat(stamp) < until


def _open_end() -> dt.datetime:
    """A moment after every transcript entry: the bound of a run that no later run of its session follows."""
    return dt.datetime.max.replace(tzinfo=dt.UTC)


def _heading(run: RunRecord) -> str:
    stage = f"Part {run['part']}" if run["part"] else "Tests"
    where = f"{stage} · round {run['round']}"
    who = f"{run['role']} ({run['model']})"
    return f"## {where} · {who} · {run['turns']} turns · ${run['cost_usd']:.2f}"


def run_lines(run: RunRecord, until: dt.datetime) -> list[str]:
    """Markdown for one run (entries from its start until `until`): prompt, messages, tool calls."""
    heading = _heading(run)
    transcript = transcripts.transcripts_dir() / f"{run['session_id']}.jsonl"
    if not run["session_id"] or not transcript.exists():
        return [heading, "", "_transcript not available_", ""]
    started = dt.datetime.fromisoformat(run["started_at"])
    lines = [heading, ""]
    for raw_line in transcript.read_text().splitlines():
        entry = json.loads(raw_line)
        if entry.get("type") in {"user", "assistant"} and _within(entry, started, until):
            lines.extend(transcripts.entry_lines(entry))
    lines.append("")
    return lines


def _next_start(runs: list[RunRecord], index: int) -> dt.datetime:
    session = runs[index]["session_id"]
    following = runs[index + 1 :]
    later = [run["started_at"] for run in following if run["session_id"] == session]
    return dt.datetime.fromisoformat(later[0]) if later else _open_end()


def render(day: int, runs: list[RunRecord]) -> str:
    """The whole AGENT_LOG.md for a day."""
    lines = [f"# Day {day} agent log", "", "Curated from the headless Claude Code sessions; file contents omitted.", ""]
    for index, run in enumerate(runs):
        lines.extend(run_lines(run, _next_start(runs, index)))
    return scrub("\n".join(lines))
