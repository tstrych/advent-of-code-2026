"""Which AoC day the unattended run targets, with the clock stopped."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.pipeline import auto

pytestmark = pytest.mark.unit

EVENT_YEAR = 2026
DECEMBER = 12
FIRST_RUN_DAY = 5
LAST_DAY = 12
CUSTOM_GRACE_HOURS = 1.5
ONE_MINUTE = dt.timedelta(minutes=1)


@dataclass(frozen=True)
class StoppedClock:
    """A `datetime` stand-in whose now() is always the same moment."""

    moment: dt.datetime

    def now(self, tz: dt.tzinfo) -> dt.datetime:
        """The stopped moment in the requested timezone."""
        return self.moment.astimezone(tz)


@pytest.fixture
def fresh_settings() -> Iterator[None]:
    """Settings re-read from the environment the test set up, and again afterwards."""
    settings.cache_clear()
    yield
    settings.cache_clear()


def grace() -> dt.timedelta:
    """The default human head start."""
    return dt.timedelta(hours=settings().pipeline.grace_hours)


def unlock(day: int) -> dt.datetime:
    """When a day's puzzle unlocks (midnight AoC time), expressed in UTC."""
    return dt.datetime(EVENT_YEAR, DECEMBER, day, tzinfo=auto.aoc_timezone()).astimezone(dt.UTC)


def day_at(monkeypatch: pytest.MonkeyPatch, moment: dt.datetime, pipeline: PipelineSettings) -> int:
    """target_day with the clock stopped at `moment`; 0 when it is outside the event."""
    clock = SimpleNamespace(datetime=StoppedClock(moment), timedelta=dt.timedelta, timezone=dt.timezone)
    monkeypatch.setattr(auto, "dt", clock)
    try:
        return auto.target_day(pipeline)
    except auto.OutsideEventError:
        return 0


class TestTargetDay:
    """Which day the unattended run picks, by the (stopped) clock."""

    def test_waits_out_the_grace_period(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A day becomes the target once its human head start is over, not a minute earlier."""
        ready = unlock(FIRST_RUN_DAY) + grace()
        pipeline = settings().pipeline
        assert day_at(monkeypatch, ready, pipeline) == FIRST_RUN_DAY
        assert day_at(monkeypatch, ready - ONE_MINUTE, pipeline) == FIRST_RUN_DAY - 1

    def test_custom_grace(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """grace_hours from the settings replaces the default."""
        pipeline = settings().pipeline.model_copy(update={"grace_hours": CUSTOM_GRACE_HOURS})
        moment = unlock(FIRST_RUN_DAY) + dt.timedelta(hours=CUSTOM_GRACE_HOURS)
        assert day_at(monkeypatch, moment, pipeline) == FIRST_RUN_DAY

    def test_nothing_before_the_event(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Before day 1's head start is over it is still November."""
        moment = unlock(1) + grace() - ONE_MINUTE
        assert day_at(monkeypatch, moment, settings().pipeline) == 0

    @pytest.mark.usefixtures("fresh_settings")
    def test_nothing_after_the_last_day(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """last_day is the final target; the day after it is outside the event."""
        monkeypatch.setenv("AOC_AOC__LAST_DAY", str(LAST_DAY))
        settings.cache_clear()
        pipeline = settings().pipeline
        assert day_at(monkeypatch, unlock(LAST_DAY) + grace(), pipeline) == LAST_DAY
        assert day_at(monkeypatch, unlock(LAST_DAY + 1) + grace(), pipeline) == 0
