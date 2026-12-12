"""Which days a run without an explicit day works on: catch-up of never-run days, the latest day, or nothing."""

from __future__ import annotations

import pytest
import time_machine
from whenever import Instant, hours

from config.settings import settings
from lib.records import Record
from tools.clock import unlock
from tools.pipeline import journal
from tools.pipeline.dispatch.event_days import Scheduled, requested_days, scheduled_days
from tools.pipeline.ledger import RunMode
from tools.publishing import github

pytestmark = pytest.mark.unit

LATEST_DAY = 5
NAMED_DAY = 9
CATCH_UP_DAYS = (1, 2, 3, 4, LATEST_DAY)
SCHEDULED_BY_MODE = ((RunMode.SUBMIT, CATCH_UP_DAYS), (RunMode.DRY, (LATEST_DAY,)))


def head_start_over(day: int) -> Instant:
    """The moment `day`'s human head start is over."""
    return unlock(day) + hours(settings().pipeline.grace_hours)


class ArchivedDays(Record):
    """Stands in for github.has_archived_email: these days already have an archived e-mail."""

    run_already: frozenset[int]

    def __call__(self, day: int) -> bool:
        """Whether `day` was run already."""
        return day in self.run_already


def test_catch_up_runs_every_never_run_day(monkeypatch: pytest.MonkeyPatch) -> None:
    """Catch-up returns the days up to the latest that have no archived e-mail, oldest first."""
    monkeypatch.setattr(github, "has_archived_email", ArchivedDays(run_already=frozenset((1, 3))))
    assert scheduled_days(settings().pipeline, head_start_over(LATEST_DAY), catch_up=True) == [2, 4, LATEST_DAY]


def test_catch_up_with_every_day_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """When every day up to the latest was run, there is nothing to do and the journal says so."""
    monkeypatch.setattr(
        github,
        "has_archived_email",
        ArchivedDays(run_already=frozenset(range(1, LATEST_DAY + 1))),
    )
    lines: list[str] = []
    monkeypatch.setattr(journal, "log", lines.append)
    assert not scheduled_days(settings().pipeline, head_start_over(LATEST_DAY), catch_up=True)
    assert lines == [f"days 1-{LATEST_DAY} were all run already, nothing to do"]


def test_outside_the_event_nothing_is_scheduled(monkeypatch: pytest.MonkeyPatch) -> None:
    """Before day 1 is ready no day runs, catching up or not."""
    lines: list[str] = []
    monkeypatch.setattr(journal, "log", lines.append)
    before = head_start_over(1) - hours(1)
    assert not scheduled_days(settings().pipeline, before, catch_up=True)
    assert lines == ["outside the event, nothing to do"]


def test_named_day_is_run_whatever_the_date() -> None:
    """A day given on the command line is the only day, in every mode."""
    for mode in RunMode:
        assert requested_days(NAMED_DAY, settings().pipeline, mode) == [NAMED_DAY]


@pytest.mark.parametrize(("mode", "expected"), SCHEDULED_BY_MODE)
def test_only_submit_runs_catch_up(
    monkeypatch: pytest.MonkeyPatch,
    mode: RunMode,
    expected: tuple[int, ...],
) -> None:
    """Without a day, a submit run catches up on never-run days; a dry run takes only the latest day."""
    monkeypatch.setattr(github, "has_archived_email", ArchivedDays(run_already=frozenset()))
    with time_machine.travel(head_start_over(LATEST_DAY).timestamp(), tick=False):
        days = requested_days(Scheduled(), settings().pipeline, mode)
    assert days == list(expected)
