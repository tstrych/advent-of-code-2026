"""advent-of-code-publish refuses a day whose `advent-of-code-test DAY` is red and publishes it once green."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import Field

from lib.records import MutableRecord, Record
from tools.process import Completed
from tools.publishing import github

pytestmark = pytest.mark.functional

DAY = 3
RED_LINE = "day03 tests RED | unit 3/4 | coverage 71%"


class RefusedError(Exception):
    """Raised by the stand-in for tools.runtime.fail."""


def refuse(message: str) -> None:
    """Stands in for fail(message) without ending the test process."""
    raise RefusedError(message)


class SuiteRun(Record):
    """A run_in_root stand-in whose advent-of-code-test run exits with `status` and prints RED_LINE last."""

    status: int

    def __call__(self, command: Sequence[str]) -> Completed:
        """The finished advent-of-code-test run."""
        return Completed(command=tuple(command), status=self.status, stdout=f"report\n{RED_LINE}\n", stderr="")


class CommitSpy(MutableRecord):
    """Stands in for commit_and_open_pull_request: records the days it was asked to publish."""

    days: list[int] = Field(default_factory=list)

    def __call__(self, day: int, _paths: list[str], _message: str, _body: Path) -> str:
        """Record the day."""
        self.days.append(day)
        return "published"


@pytest.fixture
def published(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """advent-of-code-publish DAY with fail() and the commit stubbed; collects the days it tried to publish."""
    spy = CommitSpy()
    monkeypatch.setattr(github, "fail", refuse)
    monkeypatch.setattr("sys.argv", ["advent-of-code-publish", str(DAY)])
    monkeypatch.setattr(github, "commit_and_open_pull_request", spy)
    return spy.days


def test_red_suite_is_refused(monkeypatch: pytest.MonkeyPatch, published: list[int]) -> None:
    """A red suite stops advent-of-code-publish with the suite's verdict line and nothing is committed."""
    monkeypatch.setattr(github, "run_in_root", SuiteRun(status=1))
    with pytest.raises(RefusedError, match="tests RED"):
        github.main()
    assert not published


def test_green_suite_is_published(monkeypatch: pytest.MonkeyPatch, published: list[int]) -> None:
    """A green suite lets the day through to the commit."""
    monkeypatch.setattr(github, "run_in_root", SuiteRun(status=0))
    github.main()
    assert published == [DAY]


def test_silent_red_suite_names_its_exit(monkeypatch: pytest.MonkeyPatch) -> None:
    """A red `advent-of-code-test DAY` that printed nothing is summed up by its exit status."""
    monkeypatch.setattr(
        github, "run_in_root", lambda command: Completed(command=tuple(command), status=2, stdout="", stderr="")
    )
    assert github.suite_before_publishing(DAY) == github.RedSuite(verdict=f"advent-of-code-test {DAY} exited 2")
