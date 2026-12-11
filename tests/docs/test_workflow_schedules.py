"""Scheduled GitHub workflows run only on the event's days, so the repository goes quiet once the event is over."""

from __future__ import annotations

from typing import NamedTuple

import pytest

from config.settings import settings
from tools.ops import workflows

pytestmark = pytest.mark.unit

SCHEDULE_PREFIX = "schedule "
RANGE_MARK = "-"
LIST_MARK = ","
EVERY = "*"


class Cron(NamedTuple):
    """A five-field cron line."""

    minute: str
    hour: str
    day: str
    month: str
    weekday: str


def scheduled_crons() -> dict[str, Cron]:
    """Each scheduled workflow's cron, by file name."""
    crons: dict[str, Cron] = {}
    for name, text in workflows.workflow_files().items():
        for trigger in workflows.workflow_summary(text).triggers:
            if trigger.startswith(SCHEDULE_PREFIX):
                crons[name] = Cron(*trigger.removeprefix(SCHEDULE_PREFIX).split())
    return crons


def cron_days(day_field: str) -> set[int]:
    """The days of the month a cron's day field names: `1`, `1,8` or `1-13`."""
    days: set[int] = set()
    for piece in day_field.split(LIST_MARK):
        first, _, last = piece.partition(RANGE_MARK)
        days.update(range(int(first), int(last or first) + 1))
    return days


def test_cron_days_reads_lists_and_ranges() -> None:
    """A day field with a list and a range gives every day it names."""
    assert cron_days("1,4-6") == {1, 4, 5, 6}


def test_every_schedule_stays_inside_the_event() -> None:
    """Each cron fires only in the event's month, on days from the first puzzle to the day after the last."""
    event = settings().website
    event_days = set(range(event.first_day, event.last_day + 2))
    crons = scheduled_crons()
    assert crons
    for name, cron in crons.items():
        assert (cron.month, cron.weekday) == (str(event.month), EVERY), name
        assert cron_days(cron.day) <= event_days, name
