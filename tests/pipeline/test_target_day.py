"""Which Advent of Code day the unattended run targets at a given moment."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import time_machine
from whenever import Instant, TimeDelta, hours, minutes

from config.settings import settings
from tools.clock import unlock
from tools.pipeline.dispatch import event_days

pytestmark = pytest.mark.unit

FIRST_RUN_DAY = 5
LAST_DAY = 12
CUSTOM_GRACE_HOURS = 1.5
ONE_MINUTE = minutes(1)


@pytest.fixture
def fresh_settings() -> Iterator[None]:
    """Settings re-read from the environment the test set up, and again afterwards."""
    settings.cache_clear()
    yield
    settings.cache_clear()


def grace() -> TimeDelta:
    """The default human head start."""
    return hours(settings().pipeline.grace_hours)


def ready(day: int) -> Instant:
    """The first moment `day` is the target: its unlock plus the default head start."""
    return unlock(day) + grace()


class TestTargetDay:
    """Which day the unattended run picks at `now`."""

    def test_waits_out_the_grace_period(self) -> None:
        """A day becomes the target once its human head start is over, not a minute earlier."""
        pipeline = settings().pipeline
        assert event_days.target_day(pipeline, ready(FIRST_RUN_DAY)) == FIRST_RUN_DAY
        assert event_days.target_day(pipeline, ready(FIRST_RUN_DAY) - ONE_MINUTE) == FIRST_RUN_DAY - 1

    def test_custom_grace(self) -> None:
        """grace_hours from the settings replaces the default."""
        pipeline = settings().pipeline.model_copy(update={"grace_hours": CUSTOM_GRACE_HOURS})
        moment = unlock(FIRST_RUN_DAY) + hours(CUSTOM_GRACE_HOURS)
        assert event_days.target_day(pipeline, moment) == FIRST_RUN_DAY

    def test_nothing_before_the_event(self) -> None:
        """Before day 1's head start is over it is still November."""
        with pytest.raises(event_days.OutsideEventError, match="outside days"):
            event_days.target_day(settings().pipeline, ready(1) - ONE_MINUTE)

    @pytest.mark.usefixtures("fresh_settings")
    def test_nothing_after_the_last_day(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """last_day is the final target; the day after it is outside the event."""
        monkeypatch.setenv("ADVENT_OF_CODE_WEBSITE__LAST_DAY", str(LAST_DAY))
        settings.cache_clear()
        pipeline = settings().pipeline
        assert event_days.target_day(pipeline, ready(LAST_DAY)) == LAST_DAY
        with pytest.raises(event_days.OutsideEventError, match=f"outside days 1-{LAST_DAY}"):
            event_days.target_day(pipeline, ready(LAST_DAY + 1))

    def test_frozen_clock_schedules_the_released_day(self) -> None:
        """With the wall clock frozen, Instant.now() (what the CLI passes) schedules exactly that day."""
        with time_machine.travel(ready(FIRST_RUN_DAY).timestamp(), tick=False):
            assert event_days.scheduled_days(settings().pipeline, Instant.now(), catch_up=False) == [FIRST_RUN_DAY]
