"""Autonomous daily run: fetch → Opus plans → Sonnet implements → verify → submit → email.

  aoc-auto                 catch-up: every day from the first one up to the latest one whose human head start
                           (pipeline.grace_hours, default 23.5) is over that was never run (no archived e-mail in
                           output/emails), oldest first; failed days are not retried; quiet outside the event
  aoc-auto --no-submit     only the latest released day, solve + verify, no submission
  aoc-auto 3               a specific day (resumes: parts already solved are skipped)
  aoc-auto 3 --no-submit   solve + verify only, email/print the answers it would submit
  aoc-auto 3 --rerun       re-solve a solved day: no AoC submission, no e-mail; answers are checked
                           against the ones AoC accepted, then the day is published

Each day is scaffolded, solved part by part (tools.pipeline.solver), tested (tools.pipeline.suite.phase: Opus
plans the tests, Sonnet writes them until `aoc-test N` is green; not on --no-submit or with a stuck part),
reported, recorded in usage, published (only with a green suite) and e-mailed. Submissions are made by the
runner, not by Claude, so the LLM can never spam AoC. The email reports the round each part was solved in, or
the reason plus history. Exit 1 when any processed day has a stuck part.
Config: `settings().pipeline` (models, budget, timeouts, grace) and `settings().aoc` (event days and timezone),
overridable with AOC_PIPELINE__* / AOC_AOC__* in the environment or .env.
"""

from __future__ import annotations

import argparse
import datetime as dt

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.common import load_answers, output_dir
from tools.ops import new_day, notify
from tools.pipeline import usage
from tools.pipeline.journal import log
from tools.pipeline.report import DayReport, PartResult, solved_earlier
from tools.pipeline.solver import PartSolver
from tools.pipeline.suite.phase import SuiteAgents, suite_for
from tools.publishing import pull_request
from tools.runtime import fail


class OutsideEventError(LookupError):
    """No AoC day has finished its human head start right now (before or after the event)."""


def aoc_timezone() -> dt.timezone:
    """AoC's clock: puzzles unlock at midnight in this fixed UTC offset."""
    return dt.timezone(dt.timedelta(hours=settings().aoc.utc_offset_hours))


def target_day(pipeline: PipelineSettings) -> int:
    """Latest AoC day whose human head start (grace_hours) is over; OutsideEventError outside the event."""
    event = settings().aoc
    head_start_over = dt.datetime.now(aoc_timezone()) - dt.timedelta(hours=pipeline.grace_hours)
    in_month = head_start_over.month == event.month
    if not (in_month and event.first_day <= head_start_over.day <= event.last_day):
        moment = f"{head_start_over:%Y-%m-%d %H:%M}"
        raise OutsideEventError(f"{moment} AoC time is outside days {event.first_day}-{event.last_day}")
    return head_start_over.day


def was_attempted(day: int) -> bool:
    """True once an unattended run of the day finished: every such run archives an e-mail in output/emails."""
    return any((output_dir(day) / settings().paths.emails_dir).glob("*.md"))


def scheduled_days(pipeline: PipelineSettings, *, catch_up: bool) -> list[int]:
    """Days to run without an explicit day: never-run days up to target_day (catch-up), else target_day."""
    try:
        latest = target_day(pipeline)
    except OutsideEventError:
        log("outside the event, nothing to do")
        return []
    if not catch_up:
        return [latest]
    first = settings().aoc.first_day
    pending = [day for day in range(first, latest + 1) if not was_attempted(day)]
    if not pending:
        log(f"days {first}-{latest} were all run already, nothing to do")
    return pending


def solve_day(day: int, pipeline: PipelineSettings, *, submit: bool) -> dict[int, PartResult]:
    """Solve part 1 then part 2; stop at the first unsolved part.

    Parts AoC already accepted are skipped, except on a re-run, whose whole point is to solve them again.
    """
    solved = {} if pipeline.rerun else load_answers(day).get(settings().paths.input_file, {})
    outcomes: dict[int, PartResult] = {}
    for part in (1, 2) if submit else (1,):
        earlier = solved.get(f"p{part}")
        if earlier and submit:
            outcomes[part] = solved_earlier(str(earlier))
            continue
        outcome = PartSolver(day, part, pipeline, submit=submit).solve()
        outcomes[part] = outcome
        if not outcome["ok"]:
            log(f"day{day:02d} p{part} STUCK: {outcome['reason']}")
            break
        log(f"day{day:02d} p{part} OK round {outcome['round']}")
    return outcomes


def run_day(day: int, pipeline: PipelineSettings, *, dry: bool) -> bool:
    """Scaffold, solve, test, report, record usage, publish and e-mail one day; True when a part is stuck."""
    new_day.scaffold(day)
    outcomes = solve_day(day, pipeline, submit=not dry)
    suite = suite_for(day, pipeline, outcomes, dry=dry, agents=SuiteAgents())
    part_tokens = [outcome["tokens"] for outcome in outcomes.values()]
    report = DayReport(
        day,
        outcomes,
        pipeline,
        dry=dry,
        suite=suite,
        tokens=usage.combine([*part_tokens, suite["tokens"]]),
    )
    usage.record(day, report.tokens)
    published = report.publish()
    if pipeline.rerun:
        log(f"{report.subject()} | {published}")
    else:
        notify.send(report.subject(), f"{report.body()}\nGitHub: {published}")
    return bool(report.unsolved_parts)


def main() -> None:
    """CLI entry point: aoc-auto [DAY] [--no-submit | --rerun]; exit 1 when a part is stuck."""
    parser = argparse.ArgumentParser(description="Unattended plan → implement → verify → submit → email.")
    parser.add_argument("day", nargs="?", type=int, default=0, help="one day only; default: catch up")
    parser.add_argument("--no-submit", action="store_true")
    parser.add_argument("--rerun", action="store_true", help="re-solve a solved day; verify against accepted answers")
    args = parser.parse_args()
    pipeline = settings().pipeline.model_copy(update={"rerun": args.rerun})
    catch_up = not (args.no_submit or args.rerun)
    log(pull_request.sync_base())
    days = [args.day] if args.day else scheduled_days(pipeline, catch_up=catch_up)
    stuck = [run_day(day, pipeline, dry=args.no_submit) for day in days]
    if any(stuck):
        fail(1)


if __name__ == "__main__":
    main()
