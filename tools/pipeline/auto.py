"""Autonomous daily run: fetch → Opus plans → Sonnet implements → verify → submit → email.

  aoc-auto                 catch-up: every day from 1 up to the latest one whose human head start
                           (grace_hours, default 23.5) is over that was never run (no archived e-mail in
                           output/emails), oldest first; failed days are not retried; quiet outside the event
  aoc-auto --no-submit     only the latest released day, solve + verify, no submission
  aoc-auto 3               a specific day (resumes: parts already solved are skipped)
  aoc-auto 3 --no-submit   solve + verify only, email/print the answers it would submit
  aoc-auto 3 --rerun       re-solve a solved day: no AoC submission, no e-mail; answers are checked
                           against the ones AoC accepted, then the day is published

Each day is scaffolded, solved part by part (tools.pipeline.solver), reported, recorded in usage,
published and e-mailed. Submissions are made by the runner, not by Claude, so the LLM can never spam
AoC. The email reports the round each part was solved in, or the reason plus history. Exit 1 when any
processed day has a stuck part.
Config: .aoc-auto.json  {"plan_model": "claude-opus-5-5", "impl_model": "claude-sonnet-5-5",
"budget_usd": 3, "timeout_s": 2400, "last_day": 12, "smtp_env": "~/path/to/smtp.env"}
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys

from tools.common import EMAILS_DIR, load_answers, output_dir
from tools.ops import new_day, notify
from tools.pipeline import usage
from tools.pipeline.journal import log
from tools.pipeline.report import DayReport, PartResult, solved_earlier
from tools.pipeline.solver import PartSolver

FIRST_DAY = 1
DEFAULT_LAST_DAY = 12
DEFAULT_GRACE_HOURS = 23.5
DECEMBER = 12
AOC_TIMEZONE = dt.timezone(dt.timedelta(hours=-5))


def target_day(cfg: notify.AutoConfig) -> int | None:
    """Latest AoC day whose human head start (grace_hours) is over, or None outside the event."""
    grace = dt.timedelta(hours=cfg.get("grace_hours", DEFAULT_GRACE_HOURS))
    head_start_over = dt.datetime.now(AOC_TIMEZONE) - grace
    in_event = head_start_over.month == DECEMBER and head_start_over.day <= cfg.get("last_day", DEFAULT_LAST_DAY)
    return head_start_over.day if in_event else None


def was_attempted(day: int) -> bool:
    """True once an unattended run of the day finished: every such run archives an e-mail in output/emails."""
    return any((output_dir(day) / EMAILS_DIR).glob("*.md"))


def scheduled_days(cfg: notify.AutoConfig, *, catch_up: bool) -> list[int]:
    """Days to run without an explicit day: never-run days up to target_day (catch-up), else target_day."""
    latest = target_day(cfg)
    if latest is None:
        log("outside the event, nothing to do")
        return []
    if not catch_up:
        return [latest]
    pending = [day for day in range(FIRST_DAY, latest + 1) if not was_attempted(day)]
    if not pending:
        log(f"days {FIRST_DAY}-{latest} were all run already, nothing to do")
    return pending


def solve_day(day: int, cfg: notify.AutoConfig, *, submit: bool) -> dict[int, PartResult]:
    """Solve part 1 then part 2; stop at the first unsolved part.

    Parts AoC already accepted are skipped, except on a re-run, whose whole point is to solve them again.
    """
    solved = {} if cfg.get("rerun") else load_answers(day).get("input.txt", {})
    outcomes: dict[int, PartResult] = {}
    for part in (1, 2) if submit else (1,):
        earlier = solved.get(f"p{part}")
        if earlier and submit:
            outcomes[part] = solved_earlier(str(earlier))
            continue
        outcome = PartSolver(day, part, cfg, submit=submit).solve()
        outcomes[part] = outcome
        if not outcome["ok"]:
            log(f"day{day:02d} p{part} STUCK: {outcome['reason']}")
            break
        log(f"day{day:02d} p{part} OK round {outcome['round']}")
    return outcomes


def run_day(day: int, cfg: notify.AutoConfig, *, dry: bool) -> bool:
    """Scaffold, solve, report, record usage, publish and e-mail one day; True when a part is stuck."""
    new_day.scaffold(day)
    outcomes = solve_day(day, cfg, submit=not dry)
    report = DayReport(
        day,
        outcomes,
        cfg,
        dry=dry,
        tokens=usage.combine(outcome["tokens"] for outcome in outcomes.values()),
    )
    usage.record(day, report.tokens)
    published = report.publish()
    if cfg.get("rerun"):
        log(f"{report.subject()} | {published}")
    else:
        notify.send(report.subject(), f"{report.body()}\nGitHub: {published}")
    return report.failed_part is not None


def main() -> None:
    """CLI entry point: aoc-auto [DAY] [--no-submit | --rerun]; exit 1 when a part is stuck."""
    parser = argparse.ArgumentParser(description="Unattended plan → implement → verify → submit → email.")
    parser.add_argument("day", nargs="?", type=int, help="one day only; default: catch up on never-run days")
    parser.add_argument("--no-submit", action="store_true")
    parser.add_argument("--rerun", action="store_true", help="re-solve a solved day; verify against accepted answers")
    args = parser.parse_args()
    cfg = notify.config()
    cfg["rerun"] = args.rerun
    catch_up = not (args.no_submit or args.rerun)
    days = [args.day] if args.day else scheduled_days(cfg, catch_up=catch_up)
    stuck = [run_day(day, cfg, dry=args.no_submit) for day in days]
    if any(stuck):
        sys.exit(1)


if __name__ == "__main__":
    main()
