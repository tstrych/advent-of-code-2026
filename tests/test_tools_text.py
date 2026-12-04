"""Unit tests for tools/ text and clock logic: the publish guard, scrubbing, output capping, durations, target day."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.common import ROOT
from tools.ops.notify import AutoConfig
from tools.pipeline import auto, metrics
from tools.publishing import agent_log, guard
from tools.verify import explore

NOTES = "notes.md"
DASHES = "-" * 5
PLANTED_VALUE = "planted-known-value"
FORBIDDEN_INPUT = "days/day01/input/input.txt"
HEX_PAIRS = 20
SUFFIX_LENGTH = 16
HEX_LIKE = "ab" * HEX_PAIRS
LONG_SUFFIX = "k" * SUFFIX_LENGTH
EVENT_YEAR = 2026
DECEMBER = 12
FIRST_RUN_DAY = 5
LAST_DAY = 12
CUSTOM_GRACE_HOURS = 1.5
ONE_MINUTE = dt.timedelta(minutes=1)
GRACE = dt.timedelta(hours=auto.DEFAULT_GRACE_HOURS)


@dataclass(frozen=True)
class FakeGit:
    """Stands in for `git`: these files are staged with this content."""

    staged: dict[str, str]

    def __call__(self, *arguments: str) -> str:
        """Answer `diff --cached --name-only` and `show :path`; nothing else."""
        command, *rest = arguments
        if command == "diff":
            return "\n".join(self.staged)
        if command == "show":
            return self.staged[rest[0].removeprefix(":")]
        return ""


@dataclass(frozen=True)
class StoppedClock:
    """A `datetime` stand-in whose now() is always the same moment."""

    moment: dt.datetime

    def now(self, tz: dt.tzinfo) -> dt.datetime:
        """The stopped moment in the requested timezone."""
        return self.moment.astimezone(tz)


def unlock(day: int) -> dt.datetime:
    """When a day's puzzle unlocks (midnight UTC-5), expressed in UTC."""
    return dt.datetime(EVENT_YEAR, DECEMBER, day, tzinfo=auto.AOC_TIMEZONE).astimezone(dt.UTC)


def day_at(monkeypatch: pytest.MonkeyPatch, moment: dt.datetime, settings: AutoConfig) -> int | None:
    """target_day with the clock stopped at `moment`."""
    clock = SimpleNamespace(datetime=StoppedClock(moment), timedelta=dt.timedelta)
    monkeypatch.setattr(auto, "dt", clock)
    return auto.target_day(settings)


class TestGuard:
    """The publish guard's per-line rules, fed through a fake git index."""

    @pytest.mark.parametrize(
        ("path", "line", "rules"),
        [
            (NOTES, "plain text, nothing to see", []),
            (NOTES, HEX_LIKE, ["hex token"]),
            ("uv.lock", HEX_LIKE, []),
            (NOTES, "".join((DASHES, "BEGIN OPENSSH PRIVATE KEY", DASHES)), ["private key"]),
            (NOTES, "=".join(("api_key", LONG_SUFFIX)), ["credential assignment"]),
            (NOTES, "/".join(("", "Users", "someone", NOTES)), ["home path"]),
            (NOTES, "@".join(("someone", "mail.test")), ["e-mail address"]),
            (NOTES, "bot@users.noreply.github.com, someone@example.com", []),
            (NOTES, f"value {PLANTED_VALUE} here", ["known secret value"]),
        ],
    )
    def test_line_rules(self, monkeypatch: pytest.MonkeyPatch, path: str, line: str, rules: list[str]) -> None:
        """Each rule fires on its own shape and names file and line, never the text."""
        monkeypatch.setattr(guard, "_git", FakeGit({path: f"first line\n{line}\n"}))
        monkeypatch.setattr(guard, "known_secrets", lambda: [PLANTED_VALUE])
        findings, checked = guard.scan()
        assert checked == 1
        assert [finding.rule for finding in findings] == rules
        assert all(str(finding) == f"{path}:2 {finding.rule}" for finding in findings)

    def test_forbidden_file(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Puzzle inputs are blocked by path, whatever they contain."""
        monkeypatch.setattr(guard, "_git", FakeGit({FORBIDDEN_INPUT: "1\n2\n"}))
        monkeypatch.setattr(guard, "known_secrets", list)
        findings, _ = guard.scan()
        assert [str(finding) for finding in findings] == [f"{FORBIDDEN_INPUT}:0 forbidden file"]


class TestTextHelpers:
    """agent_log.scrub, explore.capped, metrics.format_duration."""

    def test_scrub_rewrites_machine_paths(self) -> None:
        """The project becomes `.`, the rest of home becomes `~`."""
        raw = f"read {ROOT}/days/day01 and {Path.home()}/notes"
        assert agent_log.scrub(raw) == "read ./days/day01 and ~/notes"

    def test_capped_keeps_short_text(self) -> None:
        """Short output is printed as is."""
        assert explore.capped("a\nb") == "a\nb"

    def test_capped_cuts_long_output(self) -> None:
        """Too many lines or characters are cut, with a note on the original size."""
        line_count = explore.MAX_LINES * 2
        many_lines = "\n".join(map(str, range(line_count)))
        kept = many_lines.splitlines()[: explore.MAX_LINES]
        assert explore.capped(many_lines).splitlines()[: explore.MAX_LINES] == kept
        assert f"({line_count} lines" in explore.capped(many_lines)
        one_long_line = explore.capped("x" * explore.MAX_CHARS * 2)
        assert one_long_line.startswith("x" * explore.MAX_CHARS)
        assert "\n... cut" in one_long_line

    def test_capped_trailing_newline_is_not_a_cut(self) -> None:
        """Nothing was dropped, so no cut note."""
        assert "cut" not in explore.capped("a\nb\n")

    @pytest.mark.parametrize(
        ("seconds", "shown"),
        [(0.4, "0s"), (41.4, "41s"), (59.6, "1m 00s"), (125.0, "2m 05s"), (3600.0, "60m 00s")],
    )
    def test_format_duration(self, seconds: float, shown: str) -> None:
        """Seconds alone under a minute, then minutes and zero-padded seconds."""
        assert metrics.format_duration(seconds) == shown


class TestTargetDay:
    """Which day the unattended run picks, by the (stopped) clock."""

    def test_waits_out_the_grace_period(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A day becomes the target once its human head start is over, not a minute earlier."""
        ready = unlock(FIRST_RUN_DAY) + GRACE
        assert day_at(monkeypatch, ready, AutoConfig()) == FIRST_RUN_DAY
        assert day_at(monkeypatch, ready - ONE_MINUTE, AutoConfig()) == FIRST_RUN_DAY - 1

    def test_custom_grace(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """grace_hours from the config replaces the default."""
        settings = AutoConfig(grace_hours=CUSTOM_GRACE_HOURS)
        moment = unlock(FIRST_RUN_DAY) + dt.timedelta(hours=CUSTOM_GRACE_HOURS)
        assert day_at(monkeypatch, moment, settings) == FIRST_RUN_DAY

    def test_nothing_before_the_event(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Before day 1's head start is over it is still November."""
        assert day_at(monkeypatch, unlock(1) + GRACE - ONE_MINUTE, AutoConfig()) is None

    def test_nothing_after_the_last_day(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """last_day is the final target; the day after it is outside the event."""
        settings = AutoConfig(last_day=LAST_DAY)
        assert day_at(monkeypatch, unlock(LAST_DAY) + GRACE, settings) == LAST_DAY
        assert day_at(monkeypatch, unlock(LAST_DAY + 1) + GRACE, settings) is None
