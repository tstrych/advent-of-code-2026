"""Fixtures for the day suites (days/dayNN/tests/ and solution/test_*.py): the day's own files.

Puzzle material (input/: puzzle.md, input.txt, example*.txt) is private and git-ignored, so on CI it is absent:
`day_files.text(name)` then skips the test with the reason instead of failing it. output/answers.json is
committed and always readable.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Mapping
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

    def example_seconds[Puzzle](
        self,
        parse: Callable[[str], Puzzle],
        solvers: Mapping[str, Callable[[Puzzle], object]],
    ) -> dict[str, float]:
        """Seconds each example with an expected answer takes end to end: parse, then every part it answers.

        Only that the whole path runs is checked here; whether the answers are right is the acceptance tests' job.
        Skips the test when an example file is absent (private, as on CI).
        """
        seconds: dict[str, float] = {}
        for name, parts in self.answers().items():
            if not name.startswith("example"):
                continue
            started = time.perf_counter()
            puzzle = parse(self.text(name))
            for part in parts:
                solvers[part](puzzle)
            seconds[name] = time.perf_counter() - started
        return seconds


@pytest.fixture
def day_files(request: pytest.FixtureRequest) -> DayFiles:
    """The running test's day: the folder right under the days folder that holds the test module, at any depth."""
    days_folder = Path(__file__).parent
    return DayFiles(next(folder for folder in request.path.parents if folder.parent == days_folder))
