"""Publish a day to GitHub as a pull request: solution, plan and agent log on success, the status e-mail always.

usage: advent-of-code-publish DAY
  manual re-publish of days/dayNN after hand edits; refused while `advent-of-code-test DAY` is red

Each publish commits locally, pushes a fresh day/NN-<timestamp> branch and opens a PR whose body is the e-mail; CI runs
the gate on it and merges it when green (see tools/publishing/pull_request.py).

Everything lives in the day folder: solution/ (code), output/ (PLAN.md, AGENT_LOG.md, answers, attempts, emails/).
input/ is git-ignored, so puzzle text, examples and the input never leave the machine. On failure only the e-mail is
committed. Every commit passes advent-of-code-secret-guard first: anything blocked is unstaged and reported, and nothing
is pushed.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from whenever import Instant

from config.settings import repo_relative, settings
from tools.clock import file_stamp
from tools.commands import check_command, day_tests_command, quality_command
from tools.day_files import day_dir, output_files, solution_dir
from tools.process import Completed, git, run_in_root
from tools.publishing import agent_log, guard, parking
from tools.publishing.pull_request import PublishError, branch_name, open_pull_request
from tools.runtime import fail


def _first_line(completed: Completed) -> str:
    lines = completed.stdout.strip().splitlines()
    return lines[0] if lines else "(no output)"


def verification(day: int) -> str:
    """Fresh `advent-of-code-check` and `advent-of-code-lint` lines for the day."""
    check = _first_line(run_in_root(check_command([day])))
    solution_folder = repo_relative(solution_dir(day))
    lint = _first_line(run_in_root(quality_command([solution_folder], "--no-fix")))
    return f"Verification at publish time:\n  advent-of-code-check: {check}\n  advent-of-code-lint: {lint}"


def archive_email(day: int, subject: str, body: str) -> Path:
    """Save subject + body + verification (no sender/recipient) in output/emails; returns the file."""
    emails = output_files(day).emails
    emails.mkdir(parents=True, exist_ok=True)
    archived = emails / f"{file_stamp(Instant.now())}.md"
    archived.write_text(agent_log.scrub(f"# {subject}\n\n```\n{body}\n\n{verification(day)}\n```\n"))
    return archived


def has_archived_email(day: int) -> bool:
    """True once an unattended run of the day finished: every such run archives an e-mail in output/emails."""
    return any(output_files(day).emails.glob("*.md"))


def commit_and_open_pull_request(day: int, paths: list[str], message: str, body_file: Path) -> str:
    """Stage `paths`, guard them, commit, and open a PR described by `body_file`; a one-line status.

    Other days' unpublished folders are parked meanwhile, so the commit hooks see only published work.
    """
    return parking.with_others_parked(day, partial(_commit_and_open, day, paths, message, body_file))


def _commit_and_open(day: int, paths: list[str], message: str, body_file: Path) -> str:
    publishing = settings().publishing
    git("add", "--", *paths)
    findings, _checked = guard.scan()
    if findings:
        git("reset", "-q", "--", *paths)
        shown = "; ".join(map(str, findings[: publishing.shown_findings]))
        return f"NOT published, advent-of-code-secret-guard blocked {len(findings)} finding(s): {shown}"
    committed = git("commit", "-q", "-m", message, "-m", publishing.trailer)
    if not committed.succeeded:
        return f"NOT published, git commit failed: {committed.stderr.strip() or committed.stdout.strip()}"
    try:
        url = open_pull_request(branch_name(day, Instant.now()), message, body_file)
    except PublishError as error:
        return f"committed locally, pull request not opened: {error}"
    return f"published: {url}"


def publish_day(day: int, subject: str, body: str, runs: list[agent_log.RunRecord], *, solved: bool) -> str:
    """Archive the e-mail; on success also the day's solution and outputs. Returns the status line."""
    archived = archive_email(day, subject, body)
    message = f"day {day:02d}: {subject}"
    if not solved:
        return commit_and_open_pull_request(day, [repo_relative(archived)], message, archived)
    output_files(day).agent_log.write_text(agent_log.render(day, runs))
    return commit_and_open_pull_request(day, [repo_relative(day_dir(day))], message, archived)


@dataclass(frozen=True)
class GreenSuite:
    """`advent-of-code-test DAY` passed."""


@dataclass(frozen=True)
class RedSuite:
    """`advent-of-code-test DAY` failed; `verdict` is its one-line summary."""

    verdict: str


def suite_before_publishing(day: int) -> GreenSuite | RedSuite:
    """`advent-of-code-test DAY` run afresh: the same check the pipeline gates publishing on."""
    suite = run_in_root(day_tests_command(day))
    if suite.succeeded:
        return GreenSuite()
    verdict_lines = suite.stdout.strip().splitlines() or [f"advent-of-code-test {day} exited {suite.status}"]
    return RedSuite(verdict_lines[-1])


def main() -> None:
    """CLI entry point: commit and push days/dayNN as it is now, unless the day's test suite is red."""
    parser = argparse.ArgumentParser(
        prog="advent-of-code-publish", description="Commit and push days/dayNN as it is now."
    )
    parser.add_argument("day", type=int)
    day: int = parser.parse_args().day
    match suite_before_publishing(day):
        case RedSuite(verdict=verdict):
            fail(f"NOT published, the day's tests are not green: {verdict}")
        case GreenSuite():
            plan = output_files(day).plan
            print(
                commit_and_open_pull_request(day, [repo_relative(day_dir(day))], f"day {day:02d}: manual update", plan)
            )


if __name__ == "__main__":
    main()
