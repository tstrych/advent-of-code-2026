"""What the reviewer is shown: the day's tracked diff against HEAD and its new files, read from real git.

The day is planted in an isolated project copy (its own git repository), and the reviewer's view is taken there.
"""

from __future__ import annotations

import pytest

from tests.isolation import IsolatedProject
from tools.day_files import day_dir

pytestmark = pytest.mark.component

UNUSED_DAY = 97


def test_new_day_files_are_listed(isolated_project: IsolatedProject) -> None:
    """A day that is not committed yet has no tracked diff; every new file is listed for the reviewer to read."""
    solution = day_dir(UNUSED_DAY) / "solution"
    solution.mkdir(parents=True)
    (solution / "solve.py").write_text("def part1() -> int:\n    return 1\n")
    changes = "\n".join(isolated_project.probe("day-changes", str(UNUSED_DAY)))
    assert "(no changes to tracked files)" in changes
    assert f"- days/day{UNUSED_DAY}/solution/solve.py" in changes
