"""tools.day_files.existing_days: the days that have a folder, in order."""

from __future__ import annotations

import pytest

from tools.day_files import day_dir, existing_days


@pytest.mark.unit
def test_lists_each_day_folder_once_in_order() -> None:
    """Every listed day has its folder, and the list is strictly increasing."""
    days = existing_days()
    assert days == sorted(set(days))
    assert all(day_dir(day).is_dir() for day in days)


@pytest.mark.unit
def test_includes_the_first_solved_day() -> None:
    """Day 1 is in the repository, so it is listed."""
    assert 1 in existing_days()
