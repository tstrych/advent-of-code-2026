"""advent-of-code-nightly: flags pick the run mode, the base branch is synced, and a stuck part exits 1."""

from __future__ import annotations

import pytest

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import MutableRecord
from tools.answers import Part
from tools.pipeline import auto, journal
from tools.pipeline.accounting.spend import Spend
from tools.pipeline.dispatch import crash, event_days
from tools.pipeline.dispatch.agents import DayAgents
from tools.pipeline.ledger import NotMeasured, PartOutcome, RunMode, Solved, SolvedEarlier, Stuck
from tools.pipeline.report import DayReport
from tools.pipeline.review.outcome import skipped_review
from tools.pipeline.suite.outcome import skipped_suite
from tools.publishing import pull_request

pytestmark = pytest.mark.functional

DAY = 3
SYNCED = "base branch in sync"


class AutoExitedError(Exception):
    """Raised by the stand-in for exit_with, carrying the status."""


def auto_exit(status: int) -> None:
    """Stands in for exit_with: records the status without ending the test process."""
    raise AutoExitedError(status)


def stub_day_report(outcomes: dict[Part, PartOutcome]) -> DayReport:
    """A submit run's report of DAY with these part outcomes and skipped phases."""
    return DayReport(
        day=DAY,
        outcomes=outcomes,
        pipeline=settings().pipeline,
        mode=RunMode.SUBMIT,
        suite=skipped_suite("not under test"),
        review=skipped_review("not under test"),
        tokens={},
    )


def solved_report() -> DayReport:
    """Both parts solved."""
    solved = Solved(answer="1", round_number=1, runtime=NotMeasured(), spend=Spend())
    return stub_day_report({Part.ONE: solved, Part.TWO: solved})


class RequestRecorder(MutableRecord):
    """Stands in for run_requested: records what main asked for and returns the planned reports."""

    reports: list[DayReport | crash.DayCrash]
    requests: list[tuple[int | event_days.Scheduled, RunMode]]

    def __call__(self, requested: int | event_days.Scheduled, mode: RunMode) -> list[DayReport | crash.DayCrash]:
        """Record the request."""
        self.requests.append((requested, mode))
        return self.reports


def run_main(monkeypatch: pytest.MonkeyPatch, recorder: RequestRecorder, *arguments: str) -> None:
    """auto.main with `arguments` on the command line, run_requested and exit_with replaced."""
    monkeypatch.setattr(auto, "run_requested", recorder)
    monkeypatch.setattr(auto, "exit_with", auto_exit)
    monkeypatch.setattr("sys.argv", ["advent-of-code-nightly", *arguments])
    auto.main()


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        ((), (event_days.Scheduled(), RunMode.SUBMIT)),
        (("3", "--no-submit"), (DAY, RunMode.DRY)),
        (("3", "--rerun"), (DAY, RunMode.RERUN)),
    ],
)
def test_flags_pick_day_and_mode(
    monkeypatch: pytest.MonkeyPatch,
    arguments: tuple[str, ...],
    expected: tuple[int | event_days.Scheduled, RunMode],
) -> None:
    """No day means the schedule; --no-submit is a dry run, --rerun a re-run; a clean run returns normally."""
    recorder = RequestRecorder(reports=[solved_report()], requests=[])
    run_main(monkeypatch, recorder, *arguments)
    assert recorder.requests == [expected]


def test_stuck_part_exits_one(monkeypatch: pytest.MonkeyPatch) -> None:
    """Any processed day with a stuck part makes advent-of-code-nightly exit 1."""
    stuck = Stuck(reason="no plan", round_number=1, runtime=NotMeasured(), spend=Spend())
    stuck_day = stub_day_report({Part.ONE: SolvedEarlier(answer="1"), Part.TWO: stuck})
    recorder = RequestRecorder(reports=[solved_report(), stuck_day], requests=[])
    with pytest.raises(AutoExitedError, match="1"):
        run_main(monkeypatch, recorder, "3")


def test_crashed_day_exits_one(monkeypatch: pytest.MonkeyPatch) -> None:
    """A day that crashed makes advent-of-code-nightly exit 1 too."""
    recorder = RequestRecorder(
        reports=[solved_report(), crash.DayCrash(day=DAY, error="TimeoutError: timed out")], requests=[]
    )
    with pytest.raises(AutoExitedError, match="1"):
        run_main(monkeypatch, recorder, "3")


class DayRecorder(MutableRecord):
    """Stands in for run_day: records each day and the agents it got."""

    days: list[int]

    def __call__(self, day: int, _pipeline: PipelineSettings, _mode: RunMode, agents: DayAgents) -> DayReport:
        """Record the day."""
        assert agents == DayAgents()
        self.days.append(day)
        return solved_report()


def base_in_sync() -> str:
    """Stands in for pull_request.sync_base without touching git."""
    return SYNCED


def test_run_requested_syncs_then_runs_the_day(monkeypatch: pytest.MonkeyPatch) -> None:
    """The base branch is synced and journaled first, then the named day runs with the real agents."""
    lines: list[str] = []
    days = DayRecorder(days=[])
    monkeypatch.setattr(pull_request, "sync_base", base_in_sync)
    monkeypatch.setattr(journal, "log", lines.append)
    monkeypatch.setattr(auto, "run_day", days)
    assert [report.day for report in auto.run_requested(DAY, RunMode.SUBMIT)] == [DAY]
    assert (lines, days.days) == ([SYNCED], [DAY])
