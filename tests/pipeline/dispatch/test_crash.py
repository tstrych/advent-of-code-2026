"""A day whose run raises still reports: an e-mail and a GitHub issue with the traceback, and later days still run."""

from __future__ import annotations

import pytest
from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord
from tests.pipeline.conftest import GitHubSpy
from tests.pipeline.dispatch.conftest import DayOutbox
from tools.pipeline import auto
from tools.pipeline.dispatch import crash, event_days
from tools.pipeline.dispatch.agents import DayAgents
from tools.pipeline.ledger import RunMode
from tools.pipeline.report import DayReport
from tools.publishing import pull_request

pytestmark = pytest.mark.acceptance

CRASHING_DAY = 8
NEXT_DAY = 9
ERROR = "The read operation timed out"


class CrashingRuns(MutableRecord):
    """Stands in for run_day: every day it is given is recorded, then its run times out."""

    attempted: list[int] = Field(default_factory=list)

    def __call__(self, day: int, _pipeline: PipelineSettings, _mode: RunMode, _agents: DayAgents) -> DayReport:
        """Mimic run_day."""
        self.attempted.append(day)
        raise TimeoutError(ERROR)


@pytest.fixture
def crashing_runs(monkeypatch: pytest.MonkeyPatch) -> CrashingRuns:
    """run_day replaced by CrashingRuns."""
    runs = CrashingRuns()
    monkeypatch.setattr(auto, "run_day", runs)
    return runs


@pytest.mark.usefixtures("crashing_runs")
def test_crash_is_mailed_with_the_traceback(outbox: DayOutbox, github_spy: GitHubSpy) -> None:
    """The e-mail names the day and the error and carries the traceback; the same report becomes an issue."""
    crashed = crash.guarded(auto.run_day, (CRASHING_DAY, settings().pipeline, RunMode.SUBMIT, DayAgents()))
    assert isinstance(crashed, crash.DayCrash)
    subject, body = outbox.mails[0]
    assert (f"day {CRASHING_DAY}" in subject, "CRASHED" in subject) == (True, True)
    assert f"TimeoutError: {ERROR}" in body
    assert github_spy.issues == [subject]


@pytest.mark.usefixtures("crashing_runs", "github_spy")
def test_crash_is_journaled(outbox: DayOutbox) -> None:
    """The journal says which day crashed and why."""
    crash.guarded(auto.run_day, (CRASHING_DAY, settings().pipeline, RunMode.SUBMIT, DayAgents()))
    assert outbox.journal[-1] == f"day0{CRASHING_DAY} CRASHED: TimeoutError: {ERROR}"


@pytest.mark.usefixtures("outbox", "github_spy")
def test_later_days_still_run(crashing_runs: CrashingRuns, monkeypatch: pytest.MonkeyPatch) -> None:
    """A crash ends only its own day: the next requested day still runs."""
    monkeypatch.setattr(pull_request, "sync_base", lambda: "in sync")
    monkeypatch.setattr(event_days, "requested_days", lambda *_arguments: [CRASHING_DAY, NEXT_DAY])
    reports = auto.run_requested(CRASHING_DAY, RunMode.SUBMIT)
    assert all(isinstance(report, crash.DayCrash) for report in reports)
    assert crashing_runs.attempted == [CRASHING_DAY, NEXT_DAY]
