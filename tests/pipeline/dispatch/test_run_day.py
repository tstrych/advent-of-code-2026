"""One day end to end through run_day: solved, stuck, dry and re-run days, and a GitHub publish that fails."""

from __future__ import annotations

import pytest
from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord
from tests.pipeline.conftest import GitHubSpy
from tests.pipeline.dispatch.conftest import DayOutbox, green_day_agents, passing_advent_of_code_test
from tools.answers import Answers, Part
from tools.pipeline import auto
from tools.pipeline.accounting.spend import Spend
from tools.pipeline.ledger import NotMeasured, RunMode, Solved, Stuck
from tools.publishing import agent_log, github

pytestmark = pytest.mark.acceptance

DAY = 3
STUCK_REASON = "all 4 plan→implement rounds failed"
PUBLISH_FAILURE = "NOT published: gh pr create exited 1"


def nothing_accepted(_day: int) -> Answers:
    """No answers on record."""
    return {}


class PartScript(MutableRecord):
    """Solves every part in round 1, except the `stuck` ones, and records the parts it was given."""

    stuck: frozenset[Part] = frozenset()
    solved: list[Part] = Field(default_factory=list)

    def __call__(self, _day: int, part: Part, _pipeline: PipelineSettings, _mode: RunMode) -> Solved | Stuck:
        """Mimic dispatch.agents.solve_part."""
        self.solved.append(part)
        if part in self.stuck:
            return Stuck(reason=STUCK_REASON, round_number=4, runtime=NotMeasured(), spend=Spend())
        return Solved(
            answer=str(part * 10),
            round_number=1,
            runtime=NotMeasured(),
            spend=Spend(),
        )


@pytest.fixture(autouse=True)
def fresh_day(monkeypatch: pytest.MonkeyPatch) -> None:
    """No answer of the day is on record yet."""
    monkeypatch.setattr(auto, "load_answers", nothing_accepted)


def test_solved_day_is_published_and_mailed(outbox: DayOutbox, github_spy: GitHubSpy) -> None:
    """Both parts solved: scaffolded, suite run, published as solved, usage recorded, one e-mail with the status."""
    parts = PartScript()
    suite = passing_advent_of_code_test()
    report = auto.run_day(DAY, settings().pipeline, RunMode.SUBMIT, green_day_agents(suite, parts))
    assert (parts.solved, report.stuck_parts) == ([Part.ONE, Part.TWO], {})
    assert (outbox.scaffolded, outbox.recorded, suite.runs) == ([DAY], [DAY], 1)
    assert github_spy.pushed == [report.subject()]
    assert outbox.mails == [(report.subject(), outbox.mails[0][1])]
    assert outbox.mails[0][1].endswith("GitHub: published")


def test_stuck_part_stops_the_day(outbox: DayOutbox, github_spy: GitHubSpy) -> None:
    """Part 1 stuck: part 2 is never tried, no tests run, the e-mail says STUCK and becomes an issue, nothing pushed."""
    parts = PartScript(stuck=frozenset((Part.ONE,)))
    suite = passing_advent_of_code_test()
    report = auto.run_day(DAY, settings().pipeline, RunMode.SUBMIT, green_day_agents(suite, parts))
    assert (parts.solved, list(report.stuck_parts)) == ([Part.ONE], [Part.ONE])
    assert suite.runs == 0
    assert "STUCK" in outbox.mails[0][0]
    assert (github_spy.pushed, github_spy.issues) == ([], [report.subject()])
    assert any(STUCK_REASON in line for line in outbox.journal)


def test_last_day_leaves_closing_star(outbox: DayOutbox, github_spy: GitHubSpy) -> None:
    """The last day has no part 2 puzzle: part 1 is solved, tested and published; the e-mail says to claim it."""
    parts = PartScript()
    agents = green_day_agents(passing_advent_of_code_test(), parts)
    report = auto.run_day(settings().website.last_day, settings().pipeline, RunMode.SUBMIT, agents)
    assert (parts.solved, report.stuck_parts) == ([Part.ONE], {})
    assert github_spy.pushed == [report.subject()]
    assert "solved ⭐ (" in report.subject()
    assert settings().pipeline.closing_star_note in outbox.mails[0][1]


def test_dry_run_solves_part_one_only(outbox: DayOutbox, github_spy: GitHubSpy) -> None:
    """A dry run tries part 1, runs no tests, publishes nothing and still e-mails."""
    parts = PartScript()
    suite = passing_advent_of_code_test()
    auto.run_day(DAY, settings().pipeline, RunMode.DRY, green_day_agents(suite, parts))
    assert parts.solved == [Part.ONE]
    assert suite.runs == 0
    assert not github_spy.pushed
    assert outbox.mails[0][1].endswith("GitHub: dry run, not published")


def test_rerun_journals_instead_of_mailing(outbox: DayOutbox, github_spy: GitHubSpy) -> None:
    """A re-run publishes but sends no e-mail; the subject and publish status go to the journal."""
    agents = green_day_agents(passing_advent_of_code_test(), PartScript())
    report = auto.run_day(DAY, settings().pipeline, RunMode.RERUN, agents)
    assert not outbox.mails
    assert outbox.journal[-1] == f"{report.subject()} | published"
    assert github_spy.pushed


def failed_publish(_day: int, _subject: str, _body: str, _runs: list[agent_log.RunRecord]) -> str:
    """github.publish_day when the pull request could not be opened."""
    return PUBLISH_FAILURE


@pytest.mark.usefixtures("github_spy")
def test_publish_failure_is_reported_not_raised(outbox: DayOutbox, monkeypatch: pytest.MonkeyPatch) -> None:
    """A failed push still ends the day normally, and the e-mail quotes the failure."""
    monkeypatch.setattr(github, "publish_day", failed_publish)
    agents = green_day_agents(passing_advent_of_code_test(), PartScript())
    auto.run_day(DAY, settings().pipeline, RunMode.SUBMIT, agents)
    assert outbox.mails[0][1].endswith(f"GitHub: {PUBLISH_FAILURE}")
