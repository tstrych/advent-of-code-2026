"""A day whose run raised: the e-mail and a GitHub issue still go out, with the traceback, and the day stays local.

Without this a crash ended the night silently (day 8 on 2026-12-09: a submit timed out, nothing was reported).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from traceback import format_exc

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.ops import notify
from tools.pipeline import journal
from tools.pipeline.dispatch.agents import DayAgents
from tools.pipeline.ledger import RunMode
from tools.pipeline.report import DayReport, keep_locally
from tools.website.cookie import NoSessionError

type DayRun = tuple[int, PipelineSettings, RunMode, DayAgents]
type RunDay = Callable[[int, PipelineSettings, RunMode, DayAgents], DayReport]


@dataclass(frozen=True)
class DayCrash:
    """The day's run raised; `error` is the exception's last traceback line."""

    day: int
    error: str

    def subject(self) -> str:
        """The e-mail and issue title: the day and the error."""
        year = settings().website.year
        return (
            f"Advent of Code {year} day {self.day}: CRASHED: {self.error[: settings().pipeline.subject_reason_chars]}"
        )


def crash_body(crash: DayCrash, trace: str) -> str:
    """What the e-mail and the issue say: what happened, how to resume, the traceback's tail."""
    shown = settings().pipeline.crash_trace_lines
    tail = "\n".join(trace.strip().splitlines()[-shown:])
    resume = f"uv run advent-of-code-nightly {crash.day}"
    stopped = f"The run of day {crash.day} stopped on an unexpected error; nothing was pushed."
    advice = f"Resume after fixing the cause: {resume} (parts already accepted are skipped)."
    return f"{stopped}\n{advice}\n\n```\n{tail}\n```"


def report_crash(day: int, trace: str) -> DayCrash:
    """Journal, archive, open an issue for and e-mail a day whose run raised; the crash for the exit status."""
    lines = trace.strip().splitlines() or ["unknown error"]
    crash = DayCrash(day, lines[-1])
    journal.log(f"day{day:02d} CRASHED: {crash.error}")
    body = crash_body(crash, trace)
    status = keep_locally(day, crash.subject(), body, "crashed")
    notify.send(crash.subject(), f"{body}\nGitHub: {status}")
    return crash


def guarded(run_day: RunDay, day_run: DayRun) -> DayReport | DayCrash:
    """`run_day(*day_run)`; an unexpected error becomes a reported DayCrash instead of ending the night.

    A missing session is no crash of one day: it propagates and stops the whole run with how to set one up.
    """
    try:
        return run_day(*day_run)
    except NoSessionError:
        raise
    except Exception:
        return report_crash(day_run[0], format_exc())
