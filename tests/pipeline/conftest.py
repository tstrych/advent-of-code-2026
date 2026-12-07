"""Pipeline tests never write logs/auto.log, and a spy stands in for GitHub when a day would be published."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from config.settings import settings
from tools.pipeline import journal, metrics
from tools.pipeline.review import phase as review_phase
from tools.pipeline.suite import phase as suite_phase
from tools.publishing import github, pull_request
from tools.publishing.agent_log import RunRecord

ARCHIVED_EMAIL = "days/day03/output/emails/fake.md"


def ignore_log(_message: str) -> None:
    """Drop a journal line."""


def no_code_stats(_day: int) -> metrics.CodeStats:
    """Skip measuring the solution folder."""
    return metrics.CodeStats(files=1, lines=1, functions=1, classes=0, longest_function=1, quality_issues=0)


@dataclass
class GitHubSpy:
    """Records what would have been archived and pushed."""

    pushed: list[str] = field(default_factory=list)
    pushed_runs: list[RunRecord] = field(default_factory=list)
    archived: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    pushed_solved: list[bool] = field(default_factory=list)

    def publish_day(self, _day: int, subject: str, _body: str, runs: list[RunRecord], *, solved: bool) -> str:
        """Mimic github.publish_day."""
        self.pushed.append(subject)
        self.pushed_solved.append(solved)
        self.pushed_runs.extend(runs)
        return f"published: solved={solved}"

    def open_issue(self, title: str, _body_file: Path) -> str:
        """Mimic pull_request.open_issue."""
        self.issues.append(title)
        return "issue: opened"

    def archive_email(self, _day: int, subject: str, _body: str) -> str:
        """Mimic github.archive_email."""
        self.archived.append(subject)
        return ARCHIVED_EMAIL


@pytest.fixture(autouse=True)
def silent_journal(monkeypatch: pytest.MonkeyPatch) -> None:
    """No journal lines from the run, the test phase or the review loop."""
    monkeypatch.setattr(journal, "log", ignore_log)
    monkeypatch.setattr(suite_phase, "log", ignore_log)
    monkeypatch.setattr(review_phase, "log", ignore_log)


@pytest.fixture
def github_spy(monkeypatch: pytest.MonkeyPatch) -> GitHubSpy:
    """No git and no subprocesses: publishing and archiving are recorded instead."""
    spy = GitHubSpy()
    monkeypatch.setattr(github, "publish_day", spy.publish_day)
    monkeypatch.setattr(github, "archive_email", spy.archive_email)
    monkeypatch.setattr(pull_request, "open_issue", spy.open_issue)
    monkeypatch.setattr(metrics, "code_stats", no_code_stats)
    return spy


@pytest.fixture
def scratch_paths(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """days/ and logs/ pointed into `project_scratch` for the test, settings reloaded before and after."""
    monkeypatch.setenv("ADVENT_OF_CODE_PATHS__DAYS", str(project_scratch / "days"))
    monkeypatch.setenv("ADVENT_OF_CODE_PATHS__LOGS", str(project_scratch / "logs"))
    settings.cache_clear()
    yield project_scratch
    settings.cache_clear()
