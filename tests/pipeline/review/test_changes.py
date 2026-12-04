"""What the reviewer is shown: the day's tracked diff against HEAD and its new files, read from real git."""

from __future__ import annotations

import pytest

from tests.conftest import DayReservations
from tools.day_files import day_dir
from tools.pipeline.review.gate import day_changes

pytestmark = pytest.mark.component

UNUSED_DAY = 97


def test_new_day_files_are_listed(throwaway_day: DayReservations) -> None:
    """A day that is not committed yet has no tracked diff; every new file is listed for the reviewer to read."""
    day = throwaway_day(UNUSED_DAY)
    solution = day_dir(day) / "solution"
    solution.mkdir(parents=True)
    (solution / "solve.py").write_text("def part1() -> int:\n    return 1\n")
    changes = day_changes(day)
    assert "(no changes to tracked files)" in changes
    assert f"- days/day{day}/solution/solve.py" in changes
