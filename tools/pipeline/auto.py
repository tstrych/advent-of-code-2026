"""Autonomous daily run: fetch → Opus plans → Sonnet implements → verify → submit → email.

  advent-of-code-nightly                catch-up: every day from the first one up to the latest one whose human
                                        head start (pipeline.grace_hours, default 23.5) is over that was never run
                                        (no archived e-mail in output/emails), oldest first; failed days are not
                                        retried; quiet before the event; once the event is
                                        over it removes its own launchd job (advent-of-code-schedule)
  advent-of-code-nightly --no-submit    only the latest released day, solve + verify, no submission
  advent-of-code-nightly 3              a specific day (resumes: parts already solved are skipped)
  advent-of-code-nightly 3 --no-submit  solve + verify only, email/print the answers it would submit
  advent-of-code-nightly 3 --rerun      re-solve a solved day: nothing submitted, no e-mail; answers are checked
                                        against the ones Advent of Code accepted, then the day is published

Each day is scaffolded, solved part by part (tools.pipeline.solving.solver), tested (tools.pipeline.suite.phase:
Opus plans the tests, Sonnet writes them until `advent-of-code-test N` is green; not on --no-submit or with a stuck
part), reviewed (tools.pipeline.review.phase: the whole gate + a Sonnet reviewer, a separate fixer, up to
pipeline.review_rounds fix rounds; not on --no-submit), reported, recorded in usage, published (only with a green
suite and a clean review) and e-mailed. Submissions are made by the runner, not by Claude, so the LLM can never spam
Advent of Code. The email reports the round each part was solved in, or the reason plus history. Exit 1 when any
processed day has a stuck part; no Advent of Code session cookie stops with how to set one up.
Config: `settings().pipeline` (models, budget, timeouts, grace) and `settings().website` (event days and timezone),
overridable with ADVENT_OF_CODE_PIPELINE__* / ADVENT_OF_CODE_WEBSITE__* in the environment or .env.
"""

from __future__ import annotations

import argparse

from config.sections.automation import PipelineSettings
from config.settings import settings
from tools.answers import Part, load_answers
from tools.ops import new_day, notify
from tools.pipeline import journal, ledger
from tools.pipeline.dispatch import crash, event_days
from tools.pipeline.dispatch.agents import DayAgents
from tools.pipeline.report import DayReport, day_tokens, record_usage
from tools.pipeline.review.phase import review_for
from tools.pipeline.suite.phase import suite_for
from tools.publishing import pull_request
from tools.runtime import exit_with, fail
from tools.website.cookie import NoSessionError


def accepted_parts(day: int, mode: ledger.RunMode) -> dict[Part, ledger.SolvedEarlier]:
    """On a submit run, the real-input answers on record (any value, 0 included) by part; none otherwise."""
    if mode is not ledger.RunMode.SUBMIT:
        return {}
    recorded = load_answers(day).get(settings().paths.input_file, {})
    earlier = {Part.from_text(key): str(answer) for key, answer in recorded.items()}
    return {part: ledger.SolvedEarlier(answer=answer) for part, answer in earlier.items()}


def solve_day(
    day: int, pipeline: PipelineSettings, mode: ledger.RunMode, agents: DayAgents
) -> dict[Part, ledger.PartOutcome]:
    """Solve the mode's parts in order with `agents.solve_part`; stop at the first unsolved part.

    On a submit run, parts Advent of Code already accepted are skipped; a re-run's whole point is to solve them again.
    """
    accepted = accepted_parts(day, mode).items()
    parts = mode.parts_of(day)
    outcomes: dict[Part, ledger.PartOutcome] = {part: earlier for part, earlier in accepted if part in parts}
    for part in parts:
        if part in outcomes:
            continue
        outcome = agents.solve_part(day, part, pipeline, mode)
        outcomes[part] = outcome
        if isinstance(outcome, ledger.Stuck):
            journal.log(f"day{day:02d} {part.key} STUCK: {outcome.reason}")
            break
        journal.log(f"day{day:02d} {part.key} OK round {outcome.round_number}")
    return outcomes


def run_day(day: int, pipeline: PipelineSettings, mode: ledger.RunMode, agents: DayAgents) -> DayReport:
    """Scaffold, solve, test, review, report, record usage, publish and e-mail one day; returns the day's report."""
    new_day.scaffold(day)
    outcomes = solve_day(day, pipeline, mode, agents)
    suite = suite_for(day, pipeline, outcomes, mode, agents.suite)
    review = review_for(day, pipeline, suite, mode, agents.review)
    report = DayReport(
        day=day,
        outcomes=outcomes,
        pipeline=pipeline,
        mode=mode,
        suite=suite,
        review=review,
        tokens=day_tokens(outcomes, suite, review),
    )
    record_usage(report)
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


def run_requested(requested: int | event_days.Scheduled, mode: ledger.RunMode) -> list[DayReport | crash.DayCrash]:
    """Sync the base branch, then run every day the CLI asked for; the days' reports (or crashes) in order.

    A day that raises is reported as a crash (e-mail and issue) and the next day still runs.
    """
    pipeline = settings().pipeline
    journal.log(pull_request.sync_base())
    agents = DayAgents()
    days = event_days.requested_days(requested, pipeline, mode)
    return [crash.guarded(run_day, (day, pipeline, mode, agents)) for day in days]


def main() -> None:
    """CLI entry point: advent-of-code-nightly [DAY] [--no-submit | --rerun]; exit 1 on a stuck part or a crash."""
    parser = argparse.ArgumentParser(description="Unattended plan → implement → verify → submit → email.")
    parser.add_argument(
        "day", nargs="?", type=int, default=event_days.Scheduled(), help="one day only; default: catch up"
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--no-submit", action="store_true")
    modes.add_argument("--rerun", action="store_true", help="re-solve a solved day; verify against accepted answers")
    args = parser.parse_args()
    mode = run_mode(no_submit=args.no_submit, rerun=args.rerun)
    try:
        reports = run_requested(args.day, mode)
    except NoSessionError as missing:
        fail(f"advent-of-code-nightly needs an Advent of Code session to fetch and submit: {missing}")
    if any(isinstance(report, crash.DayCrash) or report.stuck_parts for report in reports):
        exit_with(1)


if __name__ == "__main__":
    main()
