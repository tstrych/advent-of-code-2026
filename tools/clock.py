"""Wall-clock time for the tools, built on `whenever` so a moment cannot lose its time zone.

Absolute moments are `Instant`s (UTC); the AoC event clock is a fixed UTC offset (`settings().aoc`), in which
every puzzle unlocks at midnight. Text read back from files goes through `parse_instant` or `parse_attempt_time`,
which fail with a TimestampError naming the value instead of guessing a zone. Elapsed-time measurement stays on
`time.monotonic` / `time.perf_counter`, which is not wall-clock time.
"""

from __future__ import annotations

from whenever import SYSTEM_TZ, Instant, OffsetDateTime, PlainDateTime, TimeDelta, hours

from config.settings import settings


class TimestampError(ValueError):
    """A stored timestamp is garbled or has no UTC offset, so it names no single moment."""


def aoc_offset() -> TimeDelta:
    """AoC's clock: a fixed offset from UTC (UTC-5 by default)."""
    return hours(settings().aoc.utc_offset_hours)


def aoc_time(moment: Instant) -> OffsetDateTime:
    """`moment` on the AoC clock, where each puzzle unlocks at midnight."""
    return moment.to_fixed_offset(aoc_offset())


def unlock(day: int) -> Instant:
    """When `day`'s puzzle of the configured event unlocks: midnight AoC time."""
    event = settings().aoc
    return OffsetDateTime(event.year, event.month, day, offset=aoc_offset()).to_instant()


def parse_instant(text: str) -> Instant:
    """An ISO 8601 timestamp with an offset (`Z`, `+00:00`, ...); TimestampError for naive or garbled text."""
    try:
        return Instant.parse_iso(text)
    except ValueError as error:
        raise TimestampError(f"timestamp {text!r} is not ISO 8601 with a UTC offset: {error}") from error


def parse_attempt_time(text: str) -> Instant:
    """An attempts.json `at`: ISO 8601 with an offset, or the legacy `YYYY-MM-DD HH:MM:SS` in machine-local time."""
    if "T" in text:
        return parse_instant(text)
    try:
        legacy = PlainDateTime.parse(text, pattern=settings().clock.legacy_attempt_pattern)
    except ValueError as error:
        raise TimestampError(f"attempt time {text!r} is neither ISO 8601 nor legacy local time: {error}") from error
    return legacy.assume_tz(SYSTEM_TZ).to_instant()


def iso_seconds(moment: Instant) -> str:
    """`moment` as ISO 8601 UTC to the second, e.g. 2026-12-05T05:30:12Z (what files store)."""
    return moment.format_iso(unit="second")


def log_stamp(moment: Instant) -> str:
    """`moment` for a journal line, e.g. 2026-12-05 05:30:12Z."""
    return moment.format(settings().clock.log_pattern)


def file_stamp(moment: Instant) -> str:
    """`moment` for a file or branch name, UTC, e.g. 20261205-053012."""
    return moment.format(settings().clock.file_pattern)
