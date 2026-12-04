"""Unit, property and fuzz tests for tools/clock.py: AoC event time and timestamps read back from files."""

from __future__ import annotations

import pytest
import time_machine
from hypothesis import given
from hypothesis import strategies as st
from whenever import SYSTEM_TZ, Instant, PlainDateTime, TimeDelta, seconds

from tools import clock

FIRST_SECOND = 0
LAST_SECOND = 4_102_444_800
PUBLISHED_AT = Instant.parse_iso("2026-12-05T05:30:12Z")
DAY_FIVE_UNLOCK = Instant.parse_iso("2026-12-05T05:00:00Z")
ONE_SECOND = seconds(1)
QUARTER_SECOND = TimeDelta.parse_iso("PT0.25S")
MAX_FUZZ_CHARS = 30
LEGACY_ATTEMPT = "2026-12-04 00:29:17"
DAY = 5

moments = st.integers(min_value=FIRST_SECOND, max_value=LAST_SECOND).map(Instant.from_timestamp)


@pytest.mark.unit
class TestEventTime:
    """Puzzles unlock at midnight on the AoC clock (UTC-5)."""

    def test_unlock_is_midnight_aoc_time(self) -> None:
        """Day 5 of the default event unlocks at 05:00 UTC on 5 December 2026."""
        assert clock.unlock(DAY) == DAY_FIVE_UNLOCK

    def test_aoc_time_shows_the_unlocked_day(self) -> None:
        """At the unlock moment the AoC clock reads midnight of that day."""
        on_aoc_clock = clock.aoc_time(clock.unlock(DAY))
        assert (on_aoc_clock.day, on_aoc_clock.hour, on_aoc_clock.minute) == (DAY, 0, 0)

    def test_one_second_earlier_is_the_previous_day(self) -> None:
        """Just before the unlock the AoC clock is still on the day before."""
        assert clock.aoc_time(clock.unlock(DAY) - ONE_SECOND).day == DAY - 1


@pytest.mark.unit
class TestFormats:
    """What journal lines, file names and stored timestamps look like."""

    def test_log_stamp(self) -> None:
        """Journal lines keep their `YYYY-MM-DD HH:MM:SSZ` shape."""
        assert clock.log_stamp(PUBLISHED_AT) == "2026-12-05 05:30:12Z"

    def test_file_stamp(self) -> None:
        """File and branch names keep their `YYYYMMDD-HHMMSS` shape, in UTC."""
        assert clock.file_stamp(PUBLISHED_AT) == "20261205-053012"

    def test_iso_seconds(self) -> None:
        """Stored timestamps are ISO 8601 UTC to the second."""
        assert clock.iso_seconds(PUBLISHED_AT) == "2026-12-05T05:30:12Z"

    def test_frozen_clock_reaches_the_formats(self) -> None:
        """Instant.now() under time_machine is the frozen moment, so stamps are reproducible."""
        with time_machine.travel(PUBLISHED_AT.timestamp(), tick=False):
            assert clock.file_stamp(Instant.now()) == "20261205-053012"


@pytest.mark.unit
class TestTimestampParsing:
    """Timestamps read back from files: old and new shapes accepted, anything zoneless refused."""

    @pytest.mark.parametrize(
        "stored",
        ["2026-12-05T05:30:12Z", "2026-12-05T05:30:12+00:00", "2026-12-05T00:30:12-05:00"],
    )
    def test_any_offset_names_the_same_moment(self, stored: str) -> None:
        """`Z`, `+00:00` (older usage.jsonl / run starts) and other offsets are all read."""
        assert clock.parse_instant(stored) == PUBLISHED_AT

    def test_transcript_milliseconds(self) -> None:
        """Claude transcripts stamp entries with milliseconds and `Z`."""
        assert clock.parse_instant("2026-12-05T05:30:12.250Z") == PUBLISHED_AT + QUARTER_SECOND

    def test_naive_timestamp_is_refused(self) -> None:
        """A timestamp without an offset names no single moment."""
        with pytest.raises(clock.TimestampError, match="2026-12-05T05:30:12"):
            clock.parse_instant("2026-12-05T05:30:12")

    def test_legacy_attempt_time_is_machine_local(self) -> None:
        """attempts.json rows written before whenever (`YYYY-MM-DD HH:MM:SS`, local time) still load."""
        expected = PlainDateTime.parse_iso(LEGACY_ATTEMPT.replace(" ", "T")).assume_tz(SYSTEM_TZ).to_instant()
        assert clock.parse_attempt_time(LEGACY_ATTEMPT) == expected

    def test_new_attempt_time_is_iso(self) -> None:
        """attempts.json rows written now are ISO 8601 UTC."""
        assert clock.parse_attempt_time("2026-12-05T05:30:12Z") == PUBLISHED_AT

    @pytest.mark.parametrize("garbled", ["", "yesterday", "2026-12-04 00:29", "2026-13-04 00:29:17"])
    def test_garbled_attempt_time_is_refused(self, garbled: str) -> None:
        """Anything else fails loudly with the offending value."""
        with pytest.raises(clock.TimestampError, match="attempt time"):
            clock.parse_attempt_time(garbled)


@pytest.mark.property
class TestRoundTrips:
    """Whatever is written can be read back as the same moment."""

    @given(moments)
    def test_iso_seconds_round_trip(self, moment: Instant) -> None:
        """parse_instant(iso_seconds(m)) == m for whole-second moments."""
        assert clock.parse_instant(clock.iso_seconds(moment)) == moment

    @given(moments)
    def test_attempt_time_round_trip(self, moment: Instant) -> None:
        """New attempts.json timestamps read back unchanged."""
        assert clock.parse_attempt_time(clock.iso_seconds(moment)) == moment

    @given(moments, moments)
    def test_file_stamps_sort_like_moments(self, earlier: Instant, later: Instant) -> None:
        """Archived e-mail names sort in time order (fixed-width UTC stamps)."""
        if earlier <= later:
            assert clock.file_stamp(earlier) <= clock.file_stamp(later)


def parse_outcome(text: str) -> str:
    """The TimestampError message for `text`, or its repr when it parsed."""
    try:
        clock.parse_attempt_time(text)
    except clock.TimestampError as error:
        return str(error)
    return repr(text)


@pytest.mark.fuzz
@given(st.text(max_size=MAX_FUZZ_CHARS))
def test_arbitrary_text_is_a_moment_or_refused(text: str) -> None:
    """Random text is either a moment or a TimestampError naming it, never another exception."""
    assert repr(text) in parse_outcome(text)
