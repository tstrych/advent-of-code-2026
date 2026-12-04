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
reviewed (tools.pipeline.review.phase: the whole gate + a Sonnet reviewer, a separate fixer, up to
pipeline.review_rounds fix rounds; not on --no-submit), reported, recorded in usage, published (only with a green
suite and a clean review) and e-mailed. Submissions are made by the
runner, not by Claude, so the LLM can never spam AoC. The email reports the round each part was solved in, or
the reason plus history. Exit 1 when any processed day has a stuck part.
Config: `settings().pipeline` (models, budget, timeouts, grace) and `settings().aoc` (event days and timezone),
overridable with AOC_PIPELINE__* / AOC_AOC__* in the environment or .env.
"""

from __future__ import annotations

import argparse

from whenever import Instant, hours

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.clock import aoc_time
from tools.day_files import load_answers, output_dir
from tools.ops import new_day, notify
from tools.pipeline import journal, ledger, usage
from tools.pipeline.report import DayReport
from tools.pipeline.review.phase import ReviewAgents, review_for
from tools.pipeline.solver import PartSolver
from tools.pipeline.suite.phase import SuiteAgents, suite_for
from tools.publishing import pull_request
from tools.runtime import exit_with


class OutsideEventError(LookupError):
    """No AoC day has finished its human head start right now (before or after the event)."""


def target_day(pipeline: PipelineSettings, now: Instant) -> int:
    """Latest AoC day whose human head start (grace_hours) is over at `now`; OutsideEventError outside the event."""
    event = settings().aoc
    head_start_over = aoc_time(now - hours(pipeline.grace_hours))
    in_month = head_start_over.month == event.month
    if not (in_month and event.first_day <= head_start_over.day <= event.last_day):
        raise OutsideEventError(f"{head_start_over} AoC time is outside days {event.first_day}-{event.last_day}")
    return head_start_over.day


def was_attempted(day: int) -> bool:
    """True once an unattended run of the day finished: every such run archives an e-mail in output/emails."""
    return any((output_dir(day) / settings().paths.emails_dir).glob("*.md"))


def scheduled_days(pipeline: PipelineSettings, now: Instant, *, catch_up: bool) -> list[int]:
    """Days to run at `now` without an explicit day: never-run days up to target_day (catch-up), else target_day."""
    try:
        latest = target_day(pipeline, now)
    except OutsideEventError:
        journal.log("outside the event, nothing to do")
        return []
    if not catch_up:
        return [latest]
    first = settings().aoc.first_day
    pending = [day for day in range(first, latest + 1) if not was_attempted(day)]
    if not pending:
        journal.log(f"days {first}-{latest} were all run already, nothing to do")
    return pending


def solve_day(day: int, pipeline: PipelineSettings, mode: ledger.RunMode) -> dict[int, ledger.PartOutcome]:
    """Solve the mode's parts in order; stop at the first unsolved part.

    On a submit run, parts AoC already accepted are skipped; a re-run's whole point is to solve them again.
    """
    submitting = mode is ledger.RunMode.SUBMIT
    solved = load_answers(day).get(settings().paths.input_file, {}) if submitting else {}
    outcomes: dict[int, ledger.PartOutcome] = {}
    for part in mode.parts:
        earlier = solved.get(f"p{part}")
        if earlier:
            outcomes[part] = ledger.SolvedEarlier(str(earlier))
            continue
        outcome = PartSolver(day, part, pipeline, mode).solve()
        outcomes[part] = outcome
        if isinstance(outcome, ledger.Stuck):
            journal.log(f"day{day:02d} p{part} STUCK: {outcome.reason}")
            break
        journal.log(f"day{day:02d} p{part} OK round {outcome.round_number}")
    return outcomes


def run_day(day: int, pipeline: PipelineSettings, mode: ledger.RunMode) -> DayReport:
    """Scaffold, solve, test, review, report, record usage, publish and e-mail one day; returns the day's report."""
    new_day.scaffold(day)
    outcomes = solve_day(day, pipeline, mode)
    suite = suite_for(day, pipeline, outcomes, mode, SuiteAgents())
    review = review_for(day, pipeline, suite, mode, ReviewAgents())
    part_tokens = [outcome.spend.tokens for outcome in outcomes.values()]
    report = DayReport(
        day,
        outcomes,
        pipeline,
        mode,
        suite=suite,
        review=review,
        tokens=usage.merge_all([*part_tokens, suite.spend.tokens, review.spend.tokens]),
    )
    usage.record(day, report.tokens)
    published = report.publish()
    if mode is ledger.RunMode.RERUN:
        journal.log(f"{report.subject()} | {published}")
    else:
        notify.send(report.subject(), f"{report.body()}\nGitHub: {published}")
    return report


def run_mode(*, no_submit: bool, rerun: bool) -> ledger.RunMode:
    """The RunMode the CLI flags select (they are mutually exclusive)."""
    if no_submit:
        return ledger.RunMode.DRY
    return ledger.RunMode.RERUN if rerun else ledger.RunMode.SUBMIT


def requested_days(given: dict[str, int], pipeline: PipelineSettings, mode: ledger.RunMode) -> list[int]:
    """The day named on the command line, else the scheduled days (catching up only when submitting)."""
    match given:
        case {"day": int() as day}:
            return [day]
        case _:
            return scheduled_days(pipeline, Instant.now(), catch_up=mode is ledger.RunMode.SUBMIT)


def main() -> None:
    """CLI entry point: aoc-auto [DAY] [--no-submit | --rerun]; exit 1 when a part is stuck."""
    parser = argparse.ArgumentParser(description="Unattended plan → implement → verify → submit → email.")
    parser.add_argument("day", nargs="?", type=int, default=argparse.SUPPRESS, help="one day only; default: catch up")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--no-submit", action="store_true")
    modes.add_argument("--rerun", action="store_true", help="re-solve a solved day; verify against accepted answers")
    args = parser.parse_args()
    mode = run_mode(no_submit=args.no_submit, rerun=args.rerun)
    pipeline = settings().pipeline
    journal.log(pull_request.sync_base())
    days = requested_days(vars(args), pipeline, mode)
    reports = [run_day(day, pipeline, mode) for day in days]
    if any(report.stuck_parts for report in reports):
        exit_with(1)


if __name__ == "__main__":
    main()
