"""Whether a day's private puzzle files are there decides if skipped kinds count (CI has none)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import kinds

pytestmark = pytest.mark.regression

DAY = 1


def test_empty_input_folder_means_absent(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CI can end up with an empty input/ folder; with no puzzle files in it the files are absent."""
    monkeypatch.setattr(kinds, "input_dir", lambda _day: project_scratch)
    assert kinds.PuzzleFiles.of(DAY) is kinds.PuzzleFiles.ABSENT


def test_folder_with_puzzle_files_means_present(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A folder holding the puzzle files counts as present."""
    (project_scratch / "example1.txt").write_text("1\n")
    monkeypatch.setattr(kinds, "input_dir", lambda _day: project_scratch)
    assert kinds.PuzzleFiles.of(DAY) is kinds.PuzzleFiles.PRESENT
