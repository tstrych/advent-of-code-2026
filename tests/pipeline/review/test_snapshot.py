"""The fixer's change as the follow-up reviewer sees it: text snapshots of a day folder and their unified diff."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.pipeline.review.snapshot import fix_diff, snapshot_of

pytestmark = pytest.mark.unit

SOLVE = "solution/solve.py"
OLD_LINE = "def part1() -> int:\n    return 1\n"
NEW_LINE = "def part1() -> int:\n    return 2\n"


def test_snapshot_reads_the_day_texts(tmp_path: Path) -> None:
    """Source, plan and answers are read, keyed by their path inside the day folder."""
    (tmp_path / "solution").mkdir()
    (tmp_path / SOLVE).write_text(OLD_LINE)
    assert snapshot_of(tmp_path) == {SOLVE: OLD_LINE}


def test_snapshot_skips_inputs_caches_and_emails(tmp_path: Path) -> None:
    """The private input, bytecode caches and archived e-mails are never part of the change."""
    for folder in ("input", "solution/__pycache__", "output/emails"):
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder / "notes.md").write_text("private")
    assert not snapshot_of(tmp_path)


def test_snapshot_skips_other_suffixes(tmp_path: Path) -> None:
    """Only the configured text suffixes are read."""
    (tmp_path / "solve.pyc").write_bytes(b"\x00")
    assert not snapshot_of(tmp_path)


def test_changed_file_is_a_unified_diff() -> None:
    """An edited line appears as removed and added, under the file's path."""
    diff = fix_diff({SOLVE: OLD_LINE}, {SOLVE: NEW_LINE})
    assert f"+++ {SOLVE}" in diff
    assert all(line in diff.splitlines() for line in ("-    return 1", "+    return 2"))


def test_new_and_deleted_files_appear() -> None:
    """A renamed file shows as the old path deleted and the new path added."""
    diff = fix_diff({"solution/dense.py": OLD_LINE}, {"solution/least_squares.py": OLD_LINE})
    assert "--- solution/dense.py" in diff
    assert "+++ solution/least_squares.py" in diff


def test_no_change_says_so() -> None:
    """A fixer that changed nothing leaves a diff that says so instead of an empty block."""
    assert fix_diff({SOLVE: OLD_LINE}, {SOLVE: OLD_LINE}) == "(the fixer changed nothing)"
