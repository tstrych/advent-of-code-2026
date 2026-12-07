"""Which days an unattended run without an explicit day works on: the puzzle calendar and the human head start."""

from __future__ import annotations

from dataclasses import dataclass

from whenever import Instant, hours

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.clock import puzzle_time
from tools.pipeline import journal, ledger
from tools.publishing import github


class OutsideEventError(LookupError):
    """No Advent of Code day has finished its human head start right now (before or after the event)."""


def target_day(pipeline: PipelineSettings, now: Instant) -> int:
    """Latest puzzle day whose human head start (grace_hours) is over at `now`; OutsideEventError outside the event."""
    event = settings().website
    head_start_over = puzzle_time(now - hours(pipeline.grace_hours))
    in_month = head_start_over.month == event.month
    if not (in_month and event.first_day <= head_start_over.day <= event.last_day):
        raise OutsideEventError(
            f"{head_start_over} Advent of Code time is outside days {event.first_day}-{event.last_day}"
        )
    return head_start_over.day


def scheduled_days(pipeline: PipelineSettings, now: Instant, *, catch_up: bool) -> list[int]:
    """Days to run at `now` without an explicit day: never-run days up to target_day (catch-up), else target_day."""
    try:
        latest = target_day(pipeline, now)
    except OutsideEventError:
        journal.log("outside the event, nothing to do")
        return []
    if not catch_up:
        return [latest]
    first = settings().website.first_day
    pending = [day for day in range(first, latest + 1) if not github.has_archived_email(day)]
    if not pending:
        journal.log(f"days {first}-{latest} were all run already, nothing to do")
    return pending


@dataclass(frozen=True)
class Scheduled:
    """No day on the command line: run the scheduled days."""


def requested_days(given: int | Scheduled, pipeline: PipelineSettings, mode: ledger.RunMode) -> list[int]:
    """The day named on the command line, else the scheduled days (catching up only when submitting)."""
    match given:
        case int() as day:
            return [day]
        case Scheduled():
            return scheduled_days(pipeline, Instant.now(), catch_up=mode is ledger.RunMode.SUBMIT)
