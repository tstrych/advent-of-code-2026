"""Nothing is a real absence, not an empty string.

Skipped phases add no subject tag, a run without a session has no transcript, a day check lists only its entries.
"""

from __future__ import annotations

import pytest
from whenever import Instant

from tools.pipeline.headless import ClaudeRun, NewSession, Resume
from tools.pipeline.review.outcome import review_subject_tags, skipped_review
from tools.pipeline.suite.outcome import (
    SuiteOutcome,
    SuiteStatus,
    empty_summary,
    skipped_suite,
    suite_section_lines,
    suite_subject_tags,
)
from tools.pipeline.suite.reason import Because, Unexplained
from tools.publishing import agent_log
from tools.verify.check import DayCheck, Entry

SESSION = "session-1"


@pytest.mark.unit
def test_skipped_phases_add_no_subject_tags() -> None:
    """A skipped suite and a skipped review contribute no tags at all."""
    assert suite_subject_tags(skipped_suite("dry run")) == ()
    assert review_subject_tags(skipped_review("dry run")) == ()


@pytest.mark.unit
def test_unexplained_phase_has_no_reason_line() -> None:
    """A red suite without a reason shows no "Reason:" line; one with a reason shows it, a skip names it."""
    red = SuiteOutcome(status=SuiteStatus.RED, reason=Unexplained(), summary=empty_summary("failing"))
    gave_up = SuiteOutcome(
        status=SuiteStatus.RED, reason=Because(text="the test writer gave up"), summary=empty_summary("failing")
    )
    assert not any("Reason:" in line for line in suite_section_lines(red))
    assert "  Reason: the test writer gave up" in suite_section_lines(gave_up)
    assert suite_section_lines(skipped_suite("dry run")) == ["Tests: not run (dry run)\n"]


@pytest.mark.unit
def test_transcript_id_follows_the_session() -> None:
    """A resumable run names its session; a run that left none has NoTranscript."""
    assert ClaudeRun(session=Resume(session_id=SESSION)).transcript_id == SESSION
    assert ClaudeRun(session=NewSession()).transcript_id == agent_log.NoTranscript()


@pytest.mark.unit
def test_run_without_transcript_says_so() -> None:
    """The agent log heads the run and says its transcript is not available."""
    record = agent_log.RunRecord(
        stage="Part 1",
        round_number=1,
        role_name="plan",
        model="opus",
        session_id=agent_log.NoTranscript(),
        started_at=Instant.now(),
        cost_usd=0,
        turns=0,
    )
    assert "_transcript not available_" in agent_log.run_lines(record, Instant.MAX)


@pytest.mark.unit
def test_day_check_lists_only_its_entries() -> None:
    """No entries: a bare PASS; a failed entry flips the day to FAIL and is listed."""
    report = DayCheck()
    assert report.line(1) == "day01 PASS"
    report.add([Entry(text="in.p1 FAIL got 1 want 2", failed=True)])
    assert report.line(1) == "day01 FAIL | in.p1 FAIL got 1 want 2"
