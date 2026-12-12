"""After the event: the nightly runs nothing and removes its own launchd job; another year is not the event."""

from __future__ import annotations

import pytest
from pydantic import Field
from whenever import Instant, OffsetDateTime, TimeDelta, hours

from config.settings import settings
from lib.records import MutableRecord
from tools.clock import puzzle_offset, unlock
from tools.ops import schedule
from tools.pipeline import journal
from tools.pipeline.dispatch.event_days import OutsideEventError, scheduled_days, target_day

pytestmark = pytest.mark.unit

EVENT_DAY = 5


def head_start() -> TimeDelta:
    """The human head start, as a span to add to a moment."""
    return hours(settings().pipeline.grace_hours)


def event_end() -> Instant:
    """The moment the last day's head start window closes: the event is over for the nightly."""
    return unlock(settings().website.last_day + 1) + head_start()


class Removals(MutableRecord):
    """Stands in for schedule.uninstall: counts how often the nightly schedule was removed."""

    calls: list[None] = Field(default_factory=list)

    def __call__(self) -> None:
        """Record one removal."""
        self.calls.append(None)


@pytest.fixture
def removals(monkeypatch: pytest.MonkeyPatch) -> Removals:
    """schedule.uninstall replaced by a recorder, so launchd is never touched."""
    recorder = Removals()
    monkeypatch.setattr(schedule, "uninstall", recorder)
    return recorder


def test_before_the_event_the_schedule_stays(removals: Removals) -> None:
    """Before day 1 is ready nothing runs, and the job stays installed for the event to come."""
    assert not scheduled_days(settings().pipeline, unlock(1), catch_up=True)
    assert not removals.calls


def test_last_day_runs_and_keeps_the_schedule(removals: Removals) -> None:
    """Just before the event ends, the last day is still the latest day and the schedule stays."""
    last_moment = event_end() - hours(1)
    assert scheduled_days(settings().pipeline, last_moment, catch_up=False) == [settings().website.last_day]
    assert not removals.calls


def test_after_the_event_the_schedule_is_removed(monkeypatch: pytest.MonkeyPatch, removals: Removals) -> None:
    """Once the last day's window has closed, nothing runs and the nightly removes its own launchd job."""
    lines: list[str] = []
    monkeypatch.setattr(journal, "log", lines.append)
    assert not scheduled_days(settings().pipeline, event_end(), catch_up=True)
    year = settings().website.year
    assert lines == [f"the {year} event is over, removing the nightly schedule"]
    assert len(removals.calls) == 1


def test_a_later_year_is_outside_the_event() -> None:
    """The same December date a year later is not a day of the configured event."""
    event = settings().website
    next_year = OffsetDateTime(event.year + 1, event.month, EVENT_DAY, offset=puzzle_offset())
    with pytest.raises(OutsideEventError, match=str(event.year)):
        target_day(settings().pipeline, next_year.to_instant() + head_start())
