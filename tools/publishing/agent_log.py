"""Curated, publishable log of the Claude runs that solved a day.

Reads each run's session transcript (~/.claude/projects/<project>/<session>.jsonl) and keeps the
prompt, Claude's messages, every tool call (tool + target, lines written) and whether it succeeded.
File contents Claude read and tool outputs are dropped, so puzzle text and the input never leak.
Absolute paths are rewritten to `.` (project) and `~` (home).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from whenever import Instant

from config.settings import project_root
from tools.clock import parse_instant
from tools.publishing import transcripts

type Entry = dict[str, object]


@dataclass(frozen=True)
class NoTranscript:
    """The run left no session (it failed before starting one), so there is no transcript to curate."""


@dataclass(frozen=True)
class RunRecord:
    """One headless Claude run made by the daily runner, as the agent log heads it.

    `stage` is what the run worked on ("Part 1", "Tests", "Review") and `role_name` who it worked as (the
    pipeline's Role values); both are plain text here because publishing sits below the pipeline.
    """

    stage: str
    round_number: int
    role_name: str
    model: str
    session_id: str | NoTranscript
    started_at: Instant
    cost_usd: float
    turns: int


def scrub(text: str) -> str:
    """Replace machine-specific absolute paths."""
    without_project = text.replace(str(project_root()), ".")
    return without_project.replace(str(Path.home()), "~")


def _within(entry: dict[str, object], started: Instant, until: Instant) -> bool:
    stamp = entry.get("timestamp")
    if not isinstance(stamp, str):
        return False
    return started <= parse_instant(stamp) < until


def _open_end() -> Instant:
    """A moment after every transcript entry: the bound of a run that no later run of its session follows."""
    return Instant.MAX


def _decoded(raw_lines: list[str]) -> tuple[list[Entry], int]:
    """The transcript's JSON objects and how many lines were not one (e.g. a last line still being written)."""
    entries: list[Entry] = []
    for raw_line in raw_lines:
        try:
            entry: object = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            entries.append(entry)
    return entries, len(raw_lines) - len(entries)


def _heading(run: RunRecord) -> str:
    where = f"{run.stage} · round {run.round_number}"
    who = f"{run.role_name} ({run.model})"
    return f"## {where} · {who} · {run.turns} turns · ${run.cost_usd:.2f}"


def run_lines(run: RunRecord, until: Instant) -> list[str]:
    """Markdown for one run (entries from its start until `until`): prompt, messages, tool calls."""
    heading = _heading(run)
    unavailable = [heading, "", "_transcript not available_", ""]
    if isinstance(run.session_id, NoTranscript):
        return unavailable
    transcript = transcripts.transcripts_dir() / f"{run.session_id}.jsonl"
    if not transcript.exists():
        return unavailable
    entries, unreadable = _decoded(transcript.read_text().splitlines())
    lines = [heading, ""]
    for entry in entries:
        if entry.get("type") in {"user", "assistant"} and _within(entry, run.started_at, until):
            lines.extend(transcripts.entry_lines(entry))
    if unreadable:
        lines.append(f"_{unreadable} transcript line(s) could not be decoded and were skipped_")
    lines.append("")
    return lines


def _next_start(runs: list[RunRecord], index: int) -> Instant:
    session = runs[index].session_id
    following = runs[index + 1 :]
    later = [run.started_at for run in following if run.session_id == session]
    return later[0] if later else _open_end()


def render(day: int, runs: list[RunRecord]) -> str:
    """The whole AGENT_LOG.md for a day."""
    lines = [f"# Day {day} agent log", "", "Curated from the headless Claude Code sessions; file contents omitted.", ""]
    for index, run in enumerate(runs):
        lines.extend(run_lines(run, _next_start(runs, index)))
    return scrub("\n".join(lines))
