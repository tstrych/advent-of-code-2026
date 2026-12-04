"""A day with an open review is not pushed and its e-mail lists the open findings; a clean one is published."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from config.settings import settings
from tests.pipeline.fakes import green_summary
from tests.pipeline.review.fakes import CLEAN_REVIEW, NAMING_FINDING, ScriptedReview, always_green, day_changes
from tools.pipeline import metrics
from tools.pipeline.ledger import PartOutcome, RunMode, SolvedEarlier
from tools.pipeline.report import DayReport
from tools.pipeline.review import phase
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.publishing import github
from tools.publishing.agent_log import RunRecord

pytestmark = pytest.mark.acceptance

DAY = 3


def no_code_stats(_day: int) -> metrics.CodeStats:
    """Skip measuring the solution folder."""
    return metrics.CodeStats(files=1, lines=1, functions=1, classes=0, longest_function=1, quality_issues=0)


@dataclass
class GitHubSpy:
    """Records what would have been pushed and archived."""

    pushed_runs: list[RunRecord] = field(default_factory=list)
    archived: list[str] = field(default_factory=list)

    def publish_day(self, _day: int, _subject: str, _body: str, runs: list[RunRecord], *, solved: bool) -> str:
        """Mimic github.publish_day."""
        self.pushed_runs.extend(runs)
        return f"published: solved={solved}"

    def archive_email(self, _day: int, subject: str, _body: str) -> str:
        """Mimic github.archive_email."""
        self.archived.append(subject)
        return "days/day03/output/emails/fake.md"


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> GitHubSpy:
    """No git, no subprocesses, no journal."""
    github_spy = GitHubSpy()
    monkeypatch.setattr(github, "publish_day", github_spy.publish_day)
    monkeypatch.setattr(github, "archive_email", github_spy.archive_email)
    monkeypatch.setattr(metrics, "code_stats", no_code_stats)
    return github_spy


def reviewed_report(claude: ScriptedReview) -> DayReport:
    """A submit-mode report for a solved, green day reviewed by `claude`."""
    outcomes: dict[int, PartOutcome] = {1: SolvedEarlier("1"), 2: SolvedEarlier("2")}
    suite = SuiteOutcome(SuiteStatus.GREEN, "", green_summary())
    agents = phase.ReviewAgents(ask=claude, run_gate=always_green(), read_changes=day_changes)
    review = phase.review_for(DAY, settings().pipeline, suite, RunMode.SUBMIT, agents)
    pipeline = settings().pipeline
    return DayReport(DAY, outcomes, pipeline, RunMode.SUBMIT, suite=suite, review=review, tokens=review.spend.tokens)


def test_open_review_is_not_published(spy: GitHubSpy) -> None:
    """Findings after every round: nothing pushed, subject and e-mail say REVIEW OPEN and list the finding."""
    report = reviewed_report(ScriptedReview([NAMING_FINDING]))
    status = report.publish()
    body = report.body()
    assert status.startswith("NOT published (REVIEW OPEN")
    assert "REVIEW OPEN" in spy.archived[0]
    assert "open: days/day03/solution/solve.py:7 generic name data → call it beams" in body
    assert "NOT published: a day goes to GitHub only with a clean review." in body


def test_clean_review_is_published_with_its_runs(spy: GitHubSpy) -> None:
    """Fixed then clean: pushed with the review runs, and the subject says so."""
    report = reviewed_report(ScriptedReview([NAMING_FINDING, CLEAN_REVIEW]))
    status = report.publish()
    assert status == "published: solved=True"
    assert "review clean" in report.subject()
    assert len(spy.pushed_runs) == len(report.review.spend.runs)


@pytest.mark.usefixtures("spy")
def test_body_shows_rounds_and_six_roles() -> None:
    """The Review section lists each round; the spend section names all six roles."""
    body = reviewed_report(ScriptedReview([NAMING_FINDING, CLEAN_REVIEW])).body()
    assert "Review: CLEAN after 1 of" in body
    assert "Round 1: gate green · 1 finding(s)" in body
    assert "review · fix), API list price:" in body
