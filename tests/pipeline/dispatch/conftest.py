"""A whole day's run with nothing real behind it: no scaffolding, no usage log, no e-mail, no GitHub."""

from __future__ import annotations

import pytest
from pydantic import Field

from lib.records import MutableRecord
from tests.pipeline.fakes import FakeClaude, FakeMutation, FakeSuite, green_summary
from tests.pipeline.review.fakes import CLEAN_REVIEW, ScriptedReview, always_green, fixed_day_changes
from tools.ops import new_day, notify
from tools.pipeline import auto, journal
from tools.pipeline.dispatch.agents import DayAgents, SolvePart
from tools.pipeline.report import DayReport
from tools.pipeline.review.phase import ReviewAgents
from tools.pipeline.suite.turns import SuiteAgents


class DayOutbox(MutableRecord):
    """What a day's run scaffolded, recorded, e-mailed and journaled."""

    scaffolded: list[int] = Field(default_factory=list)
    recorded: list[int] = Field(default_factory=list)
    mails: list[tuple[str, str]] = Field(default_factory=list)
    journal: list[str] = Field(default_factory=list)

    def scaffold(self, day: int) -> None:
        """Mimic new_day.scaffold."""
        self.scaffolded.append(day)

    def record_usage(self, report: DayReport) -> None:
        """Mimic report.record_usage."""
        self.recorded.append(report.day)

    def send(self, subject: str, body: str) -> bool:
        """Mimic notify.send."""
        self.mails.append((subject, body))
        return True

    def log(self, message: str) -> None:
        """Mimic journal.log."""
        self.journal.append(message)


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> DayOutbox:
    """run_day's side effects recorded instead of performed (tests add github_spy for GitHub)."""
    recorder = DayOutbox()
    monkeypatch.setattr(new_day, "scaffold", recorder.scaffold)
    monkeypatch.setattr(auto, "record_usage", recorder.record_usage)
    monkeypatch.setattr(notify, "send", recorder.send)
    monkeypatch.setattr(journal, "log", recorder.log)
    return recorder


def green_day_agents(suite: FakeSuite, solve_part: SolvePart) -> DayAgents:
    """A green test suite (`suite`), a clean review and `solve_part` for the parts."""
    review = ReviewAgents(
        ask=ScriptedReview(reviews=[CLEAN_REVIEW]), run_gate=always_green(), read_changes=fixed_day_changes
    )
    return DayAgents(
        solve_part=solve_part,
        suite=SuiteAgents(ask=FakeClaude(), run_suite=suite, run_mutation=FakeMutation()),
        review=review,
    )


def passing_advent_of_code_test() -> FakeSuite:
    """advent-of-code-test passing at once."""
    return FakeSuite(queued=[green_summary()])
