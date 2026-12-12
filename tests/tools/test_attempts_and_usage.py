"""Unit, component and property tests for tools/ bookkeeping: the attempts log and token usage accounting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import time_machine
from hypothesis import given
from hypothesis import strategies as st
from whenever import Instant

from tools.answers import Part
from tools.day_files import OutputFiles
from tools.pipeline.accounting import usage
from tools.website import attempts

LOG_DAY = 3
OPUS = "claude-opus"
SONNET = "claude-sonnet"
UPPER = "100"
LOWER = "40"
ACCEPTED = "7"
MAX_TOKENS = 10**6
ANSWERED_AT = Instant.parse_iso("2026-12-01T06:00:00Z")
LEGACY_AT = "2026-12-04 00:29:17"

opus_run = usage.ModelUsage(input_tokens=10, output_tokens=5, cache_write_tokens=3, cache_read_tokens=2, cost_usd=0.5)
sonnet_run = usage.ModelUsage(input_tokens=7, output_tokens=1, cost_usd=0.5)
token_counts = st.integers(min_value=0, max_value=MAX_TOKENS)
model_usages = st.builds(
    usage.ModelUsage,
    input_tokens=token_counts,
    output_tokens=token_counts,
    cache_write_tokens=token_counts,
    cache_read_tokens=token_counts,
    cost_usd=token_counts.map(float),
)
usages = st.dictionaries(st.sampled_from((OPUS, SONNET)), model_usages)


def output_files_in(folder: Path) -> OutputFiles:
    """A day's output files, all directly inside `folder`."""
    return OutputFiles(**{name: folder / name for name in OutputFiles.model_fields})


def stored_row(at: str) -> dict[str, str | int]:
    """An attempts.json row for part 1 as a file on disk holds it, answered `at`."""
    return {"part": 1, "answer": UPPER, "verdict": attempts.Verdict.TOO_HIGH, "at": at}


@pytest.fixture(name="attempt_log")
def fixture_attempt_log(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> attempts.AttemptLog:
    """Part 1 bracketed by "too high" 100 / "too low" 40, part 2 accepted as 7; re-read from disk."""
    monkeypatch.setattr(attempts, "output_files", lambda _day: output_files_in(project_scratch))
    writer = attempts.AttemptLog(LOG_DAY)
    writer.record(Part.ONE, UPPER, attempts.Outcome(verdict=attempts.Verdict.TOO_HIGH))
    writer.record(Part.ONE, LOWER, attempts.Outcome(verdict=attempts.Verdict.TOO_LOW))
    writer.record(Part.TWO, ACCEPTED, attempts.Outcome(verdict=attempts.Verdict.RIGHT))
    return attempts.AttemptLog(LOG_DAY)


@pytest.mark.unit
class TestAttempt:
    """Which guesses an earlier verdict makes impossible."""

    @pytest.mark.parametrize(
        ("verdict", "previous", "guess", "impossible"),
        [
            (attempts.Verdict.TOO_HIGH, UPPER, UPPER, True),
            (attempts.Verdict.TOO_HIGH, UPPER, "101", True),
            (attempts.Verdict.TOO_HIGH, UPPER, "99", False),
            (attempts.Verdict.TOO_LOW, UPPER, UPPER, True),
            (attempts.Verdict.TOO_LOW, UPPER, "101", False),
            (attempts.Verdict.TOO_HIGH, "-5", "-3", True),
            (attempts.Verdict.WRONG, UPPER, "5", False),
            (attempts.Verdict.TOO_HIGH, UPPER, "abc", False),
        ],
    )
    def test_rules_out(self, verdict: attempts.Verdict, previous: str, guess: str, *, impossible: bool) -> None:
        """Only numeric guesses on the wrong side of a too high/low bound are ruled out."""
        earlier = attempts.Attempt(part=Part.ONE, answer=previous, verdict=verdict, at=ANSWERED_AT)
        assert earlier.rules_out(guess) is impossible


@pytest.mark.component
class TestAttemptLog:
    """Refusing doomed guesses and judging re-runs offline."""

    @pytest.mark.parametrize(
        ("part", "guess", "refusal_start"),
        [
            (Part.ONE, UPPER, "already tried 100"),
            (Part.ONE, "150", "150 impossible, 100 was too high"),
            (Part.ONE, "30", "30 impossible, 40 was too low"),
            (Part.TWO, ACCEPTED, "already tried 7"),
        ],
    )
    def test_refuses_doomed_guesses(
        self,
        attempt_log: attempts.AttemptLog,
        part: Part,
        guess: str,
        refusal_start: str,
    ) -> None:
        """Repeated and out-of-bounds guesses come back with the reason."""
        refusal = attempt_log.refusal(part, guess)
        assert isinstance(refusal, attempts.Refused)
        assert refusal.reason.startswith(refusal_start)
        assert str(refusal.outcome()).startswith(f"rejected: {refusal_start}")

    @pytest.mark.parametrize(("part", "guess"), [(Part.ONE, "70"), (Part.TWO, "8")])
    def test_allows_open_guesses(self, attempt_log: attempts.AttemptLog, part: Part, guess: str) -> None:
        """A new guess inside the bounds may be sent."""
        assert attempt_log.refusal(part, guess) == attempts.Allowed()

    def test_records_the_frozen_moment_in_iso_utc(self, attempt_log: attempts.AttemptLog) -> None:
        """A new attempt is stamped with Instant.now() and stored as ISO 8601 UTC to the second."""
        with time_machine.travel(ANSWERED_AT.timestamp(), tick=False):
            attempt_log.record(Part.TWO, ACCEPTED, attempts.Outcome(verdict=attempts.Verdict.RIGHT))
        assert json.loads(attempt_log.path.read_text())[-1]["at"] == "2026-12-01T06:00:00Z"

    def test_legacy_local_time_rows_are_refused(self, attempt_log: attempts.AttemptLog) -> None:
        """Rows in the old local `YYYY-MM-DD HH:MM:SS` shape name no moment: none remain, so they fail loudly."""
        attempt_log.path.write_text(json.dumps([stored_row(LEGACY_AT)]))
        with pytest.raises(attempts.AttemptsFormatError, match=LEGACY_AT):
            attempts.AttemptLog(LOG_DAY)

    def test_garbled_row_fails_loudly(self, attempt_log: attempts.AttemptLog) -> None:
        """A row whose `at` names no moment raises AttemptsFormatError with the value."""
        attempt_log.path.write_text(json.dumps([stored_row("sometime")]))
        with pytest.raises(attempts.AttemptsFormatError, match="sometime"):
            attempts.AttemptLog(LOG_DAY)

    def test_offline_verdict(self, attempt_log: attempts.AttemptLog) -> None:
        """Re-runs compare with the accepted answer, and say so when there is none."""
        assert attempt_log.offline_verdict(Part.TWO, ACCEPTED) == attempts.Outcome(verdict=attempts.Verdict.RIGHT)
        assert (
            str(attempt_log.offline_verdict(Part.TWO, "8")) == "wrong (differs from the answer Advent of Code accepted)"
        )
        assert str(attempt_log.offline_verdict(Part.ONE, "70")).startswith("rejected: no accepted answer")


@pytest.mark.unit
class TestUsage:
    """Per-model token usage: parsing, merging, totals."""

    def test_from_cli_output(self) -> None:
        """CLI keys map to fields; a malformed entry counts as nothing."""
        opus_entry = {
            "inputTokens": 10,
            "outputTokens": 5,
            "cacheCreationInputTokens": 3,
            "cacheReadInputTokens": 2,
            "costUSD": 0.5,
        }
        cli_output: dict[str, object] = {"modelUsage": {OPUS: opus_entry, SONNET: "garbled"}}
        assert usage.from_cli_output(cli_output) == {OPUS: opus_run, SONNET: usage.ModelUsage()}

    def test_from_cli_output_without_usage(self) -> None:
        """No modelUsage, no models."""
        assert not usage.from_cli_output({"result": "done"})

    def test_merge_sums_per_model(self) -> None:
        """Shared models add up, the others are kept, the inputs are untouched."""
        first = {OPUS: opus_run}
        merged = usage.merge(first, {OPUS: opus_run, SONNET: sonnet_run})
        assert merged == {OPUS: opus_run + opus_run, SONNET: sonnet_run}
        assert first == {OPUS: opus_run}

    def test_combine_and_total(self) -> None:
        """Any number of runs combine per model; total sums every model."""
        combined = usage.merge_all([{OPUS: opus_run}, {SONNET: sonnet_run}, {OPUS: opus_run}])
        assert combined == {OPUS: opus_run + opus_run, SONNET: sonnet_run}
        assert usage.total(combined) == opus_run + opus_run + sonnet_run
        assert not usage.merge_all([])
        assert usage.total({}) == usage.ModelUsage()

    def test_empty_cost_is_a_float(self) -> None:
        """An empty usage (and a sum of two) is a valid float under PEP 484, where int is accepted."""
        assert (usage.ModelUsage() + usage.ModelUsage()).cost_usd == 0


@pytest.mark.property
class TestUsageProperties:
    """Token accounting invariants over generated runs."""

    @given(st.lists(usages))
    def test_combining_keeps_every_token(self, runs: list[usage.Usage]) -> None:
        """No token is lost or double-counted by combining."""
        expected = sum(usage.total(run).total_tokens for run in runs)
        assert usage.total(usage.merge_all(runs)).total_tokens == expected
