"""TESTHOME001: a day's tests live in its tests/ folder, never inside solution/."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import project_root
from tools.lint.rules import homes

pytestmark = pytest.mark.unit

MISPLACED = "days/day42/solution/panel/test_wiring.py"
EXPECTED_HOME = "days/day42/tests/unit/panel/test_wiring.py"
WELL_PLACED = (
    "days/day42/tests/unit/panel/test_wiring.py",
    "days/day42/solution/panel/wiring.py",
    "tests/lint/test_test_homes.py",
)


def test_home_mirrors_the_solution_path() -> None:
    """A misplaced test's home is the same path under tests/unit/."""
    assert homes.unit_test_home(MISPLACED) == EXPECTED_HOME


def test_misplaced_test_is_named_with_its_home() -> None:
    """The issue line names the file, the code and where the test belongs."""
    assert homes.misplaced_test_issues([MISPLACED, *WELL_PLACED]) == [
        f"{MISPLACED}:1 TESTHOME001 a test inside solution/: move it to {EXPECTED_HOME}"
    ]


@pytest.mark.parametrize("path", WELL_PLACED)
def test_tests_and_modules_in_their_homes_pass(path: str) -> None:
    """Tests under tests/ and solution modules raise nothing."""
    assert not homes.misplaced_test_issues([path])


def test_stage_reads_the_linted_folders(project_scratch: Path) -> None:
    """The stage finds a test file inside a solution folder under the linted path."""
    solution = project_scratch / "days" / "day42" / "solution"
    solution.mkdir(parents=True)
    (solution / "test_wiring.py").write_text('"""A misplaced test."""\n')
    linted = str(project_scratch.relative_to(project_root()))
    issues = homes.test_home_issues([linted])
    assert len(issues) == 1
    assert "TESTHOME001" in issues[0]
