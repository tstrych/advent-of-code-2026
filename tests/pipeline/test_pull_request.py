"""One fresh branch per published run, named after the day and the moment."""

from __future__ import annotations

import datetime as dt

import pytest

from config.settings import settings
from tools.publishing.pull_request import branch_name

pytestmark = pytest.mark.unit

DAY = 3
PUBLISHED_AT = dt.datetime.fromisoformat("2026-12-05T05:30:12+00:00")
EXPECTED_SUFFIX = "03-20261205-053012"
ONE_SECOND = dt.timedelta(seconds=1)


def test_branch_names_carry_day_and_moment() -> None:
    """Day 3 published at 05:30:12 on 5 December gets its own branch under the day prefix."""
    prefix = settings().publishing.branch_prefix
    assert branch_name(DAY, PUBLISHED_AT) == prefix + EXPECTED_SUFFIX


def test_two_runs_of_a_day_never_share_a_branch() -> None:
    """A re-run a second later pushes to a different branch, so it never collides with an open PR."""
    assert branch_name(DAY, PUBLISHED_AT) != branch_name(DAY, PUBLISHED_AT + ONE_SECOND)
