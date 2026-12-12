"""A day is pushed only when solved and green; a red suite or a STUCK part pushes nothing and opens an issue."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.conftest import GitHubSpy
from tests.pipeline.fakes import FakeClaude, FakeMutation, FakeSuite, green_summary, red_summary
from tools.answers import Part
from tools.kinds import SuiteSummary
from tools.pipeline.accounting.spend import Spend
from tools.pipeline.ledger import NotMeasured, PartOutcome, RunMode, SolvedEarlier, Stuck
from tools.pipeline.report import DayReport
from tools.pipeline.review.outcome import skipped_review
from tools.pipeline.suite import phase
from tools.pipeline.suite.outcome import SuiteOutcome, skipped_suite
from tools.pipeline.suite.turns import SuiteAgents

pytestmark = pytest.mark.acceptance

DAY = 3


def day_report(suite: SuiteOutcome) -> DayReport:
    """A submit-mode report for a solved day with the given suite."""
    outcomes: dict[Part, PartOutcome] = {Part.ONE: SolvedEarlier(answer="1"), Part.TWO: SolvedEarlier(answer="2")}
    return DayReport(
        day=DAY,
        outcomes=outcomes,
        pipeline=settings().pipeline,
        mode=RunMode.SUBMIT,
        suite=suite,
        review=skipped_review("not under test"),
        tokens=suite.spend.tokens,
    )


def suite_with(*summaries: SuiteSummary) -> SuiteOutcome:
    """Run the phase against queued advent-of-code-test summaries."""
    fake_suite = FakeSuite(queued=list(summaries))
    agents = SuiteAgents(ask=FakeClaude(), run_suite=fake_suite, run_mutation=FakeMutation())
    outcomes: dict[Part, PartOutcome] = {Part.ONE: SolvedEarlier(answer="1"), Part.TWO: SolvedEarlier(answer="2")}
    return phase.suite_for(DAY, settings().pipeline, outcomes, RunMode.SUBMIT, agents)


def test_green_suite_is_published_with_its_runs(github_spy: GitHubSpy) -> None:
    """Green: pushed as before, the subject counts the passing tests, AGENT_LOG gets the test runs."""
    green = day_report(suite_with(green_summary()))
    status = green.publish()
    passed = len(settings().testing.required_day_kinds) * 2
    assert status == "published"
    assert f"tests {passed}✓" in github_spy.pushed[0]
    assert len(github_spy.pushed_runs) == len(green.suite.spend.runs)


def test_red_suite_is_not_pushed(github_spy: GitHubSpy) -> None:
    """Red: nothing is pushed, the e-mail is only archived, subject and status say TESTS RED."""
    red = day_report(suite_with(red_summary()))
    status = red.publish()
    assert not github_spy.pushed
    assert "TESTS RED" in github_spy.archived[0]
    assert status.startswith("NOT published (TESTS RED")
    assert ("test_unit.py::test_parse" in status, github_spy.issues) == (True, github_spy.archived)
    assert "Tests: RED" in red.body()


@pytest.mark.usefixtures("github_spy")
def test_body_shows_kinds_and_split() -> None:
    """The Tests section lists every kind and coverage; the spend section names the test roles."""
    body = day_report(suite_with(red_summary(), green_summary())).body()
    assert "Tests: GREEN after 1 of" in body
    assert "coverage 100.0%" in body
    assert all(kind in body for kind in settings().testing.required_day_kinds)
    assert "test implement" in body


def test_stuck_part_opens_an_issue(github_spy: GitHubSpy) -> None:
    """A STUCK part: nothing is committed or pushed, the e-mail is archived and becomes a GitHub issue."""
    outcomes: dict[Part, PartOutcome] = {
        Part.ONE: SolvedEarlier(answer="1"),
        Part.TWO: Stuck(reason="the planner gave up", round_number=1, runtime=NotMeasured(), spend=Spend()),
    }
    report = DayReport(
        day=DAY,
        outcomes=outcomes,
        pipeline=settings().pipeline,
        mode=RunMode.SUBMIT,
        suite=skipped_suite("part 2 is stuck"),
        review=skipped_review("tests skipped"),
    )
    status = report.publish()
    assert not github_spy.pushed
    assert github_spy.issues == github_spy.archived == [report.subject()]
    assert status.startswith("NOT published (part 2 STUCK")
