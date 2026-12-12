"""Round 1 reviews the whole day; later rounds review only the fixer's change against the previous findings."""

from __future__ import annotations

import pytest

from tests.pipeline.review.fakes import (
    CLEAN_REVIEW,
    DAY,
    NAMING_FINDING,
    ScriptedReview,
    always_green,
    fixed_day_changes,
    run_loop,
)

pytestmark = pytest.mark.functional


def test_first_review_reads_the_whole_day() -> None:
    """Round 1 reviews the day's changes and new files in full."""
    claude = ScriptedReview(reviews=[CLEAN_REVIEW])
    run_loop(claude, always_green())
    assert fixed_day_changes(DAY) in claude.review_calls[0]


def test_follow_up_lists_the_previous_findings() -> None:
    """Round 2's reviewer is told what round 1 found."""
    claude = ScriptedReview(reviews=[NAMING_FINDING, CLEAN_REVIEW])
    run_loop(claude, always_green())
    assert "solve.py:7 generic name data" in claude.review_calls[1]


def test_follow_up_sees_the_fix_diff() -> None:
    """Round 2's reviewer gets the fixer's diff instead of the whole day again."""
    claude = ScriptedReview(reviews=[NAMING_FINDING, CLEAN_REVIEW])
    run_loop(claude, always_green())
    follow_up = claude.review_calls[1]
    assert "+beams = 1" in follow_up.splitlines()
    assert fixed_day_changes(DAY) not in follow_up
