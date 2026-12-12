"""A transcript whose last line is still being written does not stop publishing: the line is skipped and counted."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from whenever import Instant

from tools.publishing import agent_log, transcripts

pytestmark = pytest.mark.regression

TRANSCRIPT_ID = "half-written"
STARTED = Instant.parse_iso("2026-12-05T05:30:00Z")


def test_unreadable_last_line_is_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The readable prompt is kept and the log says one line was skipped."""
    monkeypatch.setattr(transcripts, "transcripts_dir", lambda: tmp_path)
    prompt = {"type": "user", "timestamp": "2026-12-05T05:31:00Z", "message": {"content": "/day 5"}}
    half_written = '{"type": "assist'
    transcript = tmp_path / f"{TRANSCRIPT_ID}.jsonl"
    transcript.write_text("\n".join((json.dumps(prompt), half_written)))
    record = agent_log.RunRecord(
        stage="Part 1",
        round_number=1,
        role_name="plan",
        model="opus",
        session_id=TRANSCRIPT_ID,
        started_at=STARTED,
        cost_usd=0,
        turns=1,
    )
    rendered = "\n".join(agent_log.run_lines(record, Instant.MAX))
    assert "/day 5" in rendered
    assert "_1 transcript line(s) could not be decoded and were skipped_" in rendered
