"""A day is pushed only when its test suite is green; a red suite pushes nothing and says TESTS RED."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from config.settings import settings
from tests.pipeline.fakes import FakeClaude, FakeSuite, green_summary, red_summary
from tools.kinds import SuiteSummary
from tools.pipeline import metrics
from tools.pipeline.ledger import PartOutcome, RunMode, SolvedEarlier
from tools.pipeline.report import DayReport
from tools.pipeline.review.outcome import skipped_review
from tools.pipeline.suite import phase
from tools.pipeline.suite.outcome import SuiteOutcome
from tools.publishing import github
from tools.publishing.agent_log import RunRecord

pytestmark = pytest.mark.acceptance

DAY = 3
ARCHIVED = "days/day03/output/emails/fake.md"


def ignore_log(_message: str) -> None:
    """Keep logs/auto.log untouched."""


def no_code_stats(_day: int) -> metrics.CodeStats:
    """Skip measuring the solution folder."""
    return metrics.CodeStats(files=1, lines=1, functions=1, classes=0, longest_function=1, quality_issues=0)


@dataclass
class GitHubSpy:
    """Records what would have been archived and pushed."""

    pushed: list[str] = field(default_factory=list)
    pushed_runs: list[RunRecord] = field(default_factory=list)
    archived: list[str] = field(default_factory=list)
    pushed_solved: list[bool] = field(default_factory=list)

    def publish_day(self, _day: int, subject: str, _body: str, runs: list[RunRecord], *, solved: bool) -> str:
        """Mimic github.publish_day."""
        self.pushed.append(subject)
        self.pushed_solved.append(solved)
        self.pushed_runs.extend(runs)
        return "published: fake"

    def archive_email(self, _day: int, subject: str, _body: str) -> str:
        """Mimic github.archive_email."""
        self.archived.append(subject)
        return ARCHIVED


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> GitHubSpy:
    """No git, no subprocesses, no journal."""
    github_spy = GitHubSpy()
    monkeypatch.setattr(github, "publish_day", github_spy.publish_day)
    monkeypatch.setattr(github, "archive_email", github_spy.archive_email)
    monkeypatch.setattr(metrics, "code_stats", no_code_stats)
    monkeypatch.setattr(phase, "log", ignore_log)
    return github_spy


def day_report(suite: SuiteOutcome) -> DayReport:
    """A submit-mode report for a solved day with the given suite."""
    outcomes: dict[int, PartOutcome] = {1: SolvedEarlier("1"), 2: SolvedEarlier("2")}
    return DayReport(
        DAY,
        outcomes,
        settings().pipeline,
        RunMode.SUBMIT,
        suite=suite,
        review=skipped_review("not under test"),
        tokens=suite.spend.tokens,
    )


def suite_with(*summaries: SuiteSummary) -> SuiteOutcome:
    """Run the phase against queued aoc-test summaries."""
    agents = phase.SuiteAgents(ask=FakeClaude(), run_suite=FakeSuite(list(summaries)))
    outcomes: dict[int, PartOutcome] = {1: SolvedEarlier("1"), 2: SolvedEarlier("2")}
    return phase.suite_for(DAY, settings().pipeline, outcomes, RunMode.SUBMIT, agents)


def test_green_suite_is_published_with_its_runs(spy: GitHubSpy) -> None:
    """Green: pushed as before, the subject counts the passing tests, AGENT_LOG gets the test runs."""
    green = day_report(suite_with(green_summary()))
    status = green.publish()
    passed = len(settings().testing.required_day_kinds) * 2
    assert status == "published: fake"
    assert f"tests {passed}✓" in spy.pushed[0]
    assert len(spy.pushed_runs) == len(green.suite.spend.runs)
    assert spy.pushed_solved == [True]


def test_red_suite_is_not_pushed(spy: GitHubSpy) -> None:
    """Red: nothing is pushed, the e-mail is only archived, subject and status say TESTS RED."""
    red = day_report(suite_with(red_summary()))
    status = red.publish()
    assert not spy.pushed
    assert "TESTS RED" in spy.archived[0]
    assert status.startswith("NOT published (TESTS RED")
    assert "test_unit.py::test_parse" in status
    assert "Tests: RED" in red.body()


@pytest.mark.usefixtures("spy")
def test_body_shows_kinds_and_split() -> None:
    """The Tests section lists every kind and coverage; the spend section names the test roles."""
    body = day_report(suite_with(red_summary(), green_summary())).body()
    assert "Tests: GREEN after 1 of" in body
    assert "coverage 100.0%" in body
    assert all(kind in body for kind in settings().testing.required_day_kinds)
    assert "test implement" in body
