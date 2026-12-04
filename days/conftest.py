"""Fixtures for the day suites (days/dayNN/tests/ and solution/test_*.py): the day's own files.

Puzzle material (input/: puzzle.md, input.txt, example*.txt) is private and git-ignored, so on CI it is absent:
`day_files.text(name)` then skips the test with the reason instead of failing it. output/answers.json is
committed and always readable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from lib.answer import Answer


@dataclass(frozen=True)
class DayFiles:
    """The files of the day whose test is running (days/dayNN/)."""

    folder: Path

    def text(self, name: str) -> str:
        """input/<name> (e.g. example1.txt, input.txt); skips the test when the private file is absent."""
        puzzle_file = self.folder / "input" / name
        if not puzzle_file.exists():
            missing = puzzle_file.relative_to(self.folder.parent)
            pytest.skip(f"{missing} missing: puzzle data is private and git-ignored")
        return puzzle_file.read_text()

    def answers(self) -> dict[str, dict[str, Answer]]:
        """output/answers.json as {file: {part: answer}}, JSON nulls (no expectation) dropped."""
        stored: dict[str, dict[str, Answer]] = json.loads((self.folder / "output" / "answers.json").read_text())
        return {
            filename: {part: answer for part, answer in parts.items() if answer is not None}
            for filename, parts in stored.items()
        }


@pytest.fixture
def day_files(request: pytest.FixtureRequest) -> DayFiles:
    """The running test's day: its module sits in days/dayNN/tests/ or days/dayNN/solution/."""
    return DayFiles(request.path.parents[1])
