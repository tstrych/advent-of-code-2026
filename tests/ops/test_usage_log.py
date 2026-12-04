"""logs/usage.jsonl lines are validated UsageEntry records: written by record(), summed by season()."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from tools.pipeline.accounting import usage

OPUS = "claude-opus"
DAY = 4
NEW_COST = 0.25
SEASON_COST = 0.75
OLD_LINE = '{"day": 2, "at": "2026-12-04T02:26:35", "models": {"claude-opus": {"input_tokens": 3, "cost_usd": 0.5}}}'


@pytest.fixture
def log_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """usage_log() pointed at a scratch file holding one line written by an older version."""
    log_path = tmp_path / "usage.jsonl"
    log_path.write_text(f"{OLD_LINE}\n")
    monkeypatch.setattr(usage, "usage_log", lambda: log_path)
    return log_path


@pytest.mark.component
def test_season_sums_old_and_new_lines(log_file: Path) -> None:
    """A recorded day and an older line (no UTC offset in `at`) both count."""
    usage.record(DAY, {OPUS: usage.ModelUsage(input_tokens=2, cost_usd=NEW_COST)})
    season_usage, days = usage.season()
    assert season_usage == {OPUS: usage.ModelUsage(input_tokens=5, cost_usd=SEASON_COST)}
    assert days == len(log_file.read_text().splitlines())


@pytest.mark.component
def test_malformed_line_fails_loudly(log_file: Path) -> None:
    """A line with an unknown field is a ValidationError, not silently skipped."""
    log_file.write_text('{"day": 1, "at": "x", "models": {}, "surprise": 1}\n')
    with pytest.raises(ValidationError, match="surprise"):
        usage.season()
