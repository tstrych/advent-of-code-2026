"""A day with an open review is not pushed and its e-mail lists the open findings; a clean one is published."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.conftest import GitHubSpy
from tests.pipeline.fakes import green_summary
from tests.pipeline.review.fakes import CLEAN_REVIEW, NAMING_FINDING, ScriptedReview, always_green, fixed_day_changes
from tools.answers import Part
from tools.pipeline.ledger import PartOutcome, RunMode, SolvedEarlier
from tools.pipeline.report import DayReport
from tools.pipeline.review import phase
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.pipeline.suite.reason import Unexplained

pytestmark = pytest.mark.acceptance

DAY = 3


def reviewed_report(claude: ScriptedReview) -> DayReport:
    """A submit-mode report for a solved, green day reviewed by `claude`."""
    outcomes: dict[Part, PartOutcome] = {Part.ONE: SolvedEarlier(answer="1"), Part.TWO: SolvedEarlier(answer="2")}
    suite = SuiteOutcome(status=SuiteStatus.GREEN, reason=Unexplained(), summary=green_summary())
    agents = phase.ReviewAgents(ask=claude, run_gate=always_green(), read_changes=fixed_day_changes)
    review = phase.review_for(DAY, settings().pipeline, suite, RunMode.SUBMIT, agents)
    pipeline = settings().pipeline
    return DayReport(
        day=DAY,
        outcomes=outcomes,
        pipeline=pipeline,
        mode=RunMode.SUBMIT,
        suite=suite,
        review=review,
        tokens=review.spend.tokens,
    )


def test_open_review_is_not_published(github_spy: GitHubSpy) -> None:
    """Findings after every round: nothing pushed, subject and e-mail say REVIEW OPEN and list the finding."""
    report = reviewed_report(ScriptedReview(reviews=[NAMING_FINDING]))
    status = report.publish()
    body = report.body()
    assert status.startswith("NOT published (REVIEW OPEN")
    assert "REVIEW OPEN" in github_spy.archived[0]
    assert "open: days/day03/solution/solve.py:7 generic name data → call it beams" in body
    assert "NOT published: a day goes to GitHub only with a clean review." in body


def test_clean_review_is_published_with_its_runs(github_spy: GitHubSpy) -> None:
    """Fixed then clean: pushed with the review runs, and the subject says so."""
    report = reviewed_report(ScriptedReview(reviews=[NAMING_FINDING, CLEAN_REVIEW]))
    status = report.publish()
    assert status == "published"
    assert "review clean" in report.subject()
    assert len(github_spy.pushed_runs) == len(report.review.spend.runs)


@pytest.mark.usefixtures("github_spy")
def test_body_shows_rounds_and_six_roles() -> None:
    """The Review section lists each round; the spend section names all six roles."""
    body = reviewed_report(ScriptedReview(reviews=[NAMING_FINDING, CLEAN_REVIEW])).body()
    assert "Review: CLEAN after 1 of" in body
    assert "Round 1: gate green · 1 finding(s)" in body
    assert "review · fix), API list price:" in body
