"""The agent log picks each run's transcript entries by time, and refuses timestamps without an offset."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from whenever import Instant, minutes

from config.settings import settings
from tools.clock import TimestampError
from tools.publishing import agent_log, transcripts

pytestmark = pytest.mark.component

SESSION = "session-1"
STARTED = Instant.parse_iso("2026-12-05T05:30:00Z")
BEFORE = "2026-12-05T05:29:59.999Z"
DURING = "2026-12-05T00:31:00-05:00"
NAIVE = "2026-12-05T05:31:00"
RUN_COST_USD = 1.5


@pytest.fixture
def transcript_folder(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Settings pointing transcripts at a scratch folder; the session's transcript goes in the returned folder."""
    monkeypatch.setenv("ADVENT_OF_CODE_AGENT_LOG__TRANSCRIPTS", str(project_scratch))
    settings.cache_clear()
    folder = transcripts.transcripts_dir()
    folder.mkdir(parents=True)
    yield folder
    settings.cache_clear()


def write_prompts(folder: Path, stamped: dict[str, str]) -> None:
    """A transcript of user prompts, one per {timestamp: prompt}."""
    entries = [
        json.dumps({"type": "user", "timestamp": stamp, "message": {"content": prompt}})
        for stamp, prompt in stamped.items()
    ]
    (folder / f"{SESSION}.jsonl").write_text("\n".join(entries))


def run_record() -> agent_log.RunRecord:
    """One planner run of the session, started at STARTED."""
    return agent_log.RunRecord(
        stage="Part 1",
        round_number=1,
        role_name="plan",
        model="opus",
        session_id=SESSION,
        started_at=STARTED,
        cost_usd=RUN_COST_USD,
        turns=1,
    )


def test_keeps_only_entries_inside_the_run(transcript_folder: Path) -> None:
    """Entries before the start are dropped; offsets other than Z compare as the same moments."""
    write_prompts(transcript_folder, {BEFORE: "earlier", DURING: "during"})
    rendered = "\n".join(agent_log.run_lines(run_record(), STARTED + minutes(5)))
    assert "during" in rendered
    assert "earlier" not in rendered


def test_naive_transcript_timestamp_fails_loudly(transcript_folder: Path) -> None:
    """A timestamp without an offset is a TimestampError naming it, not a silent guess."""
    write_prompts(transcript_folder, {NAIVE: "during"})
    with pytest.raises(TimestampError, match=NAIVE):
        agent_log.run_lines(run_record(), Instant.MAX)
