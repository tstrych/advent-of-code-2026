"""Publish a day to GitHub as a pull request: solution, plan and agent log on success, the status e-mail always.

usage: aoc-publish DAY   (manual re-publish of days/dayNN after hand edits)

Each publish commits locally, pushes a fresh day/NN-<timestamp> branch and opens a PR whose body is the e-mail;
CI runs the gate on it and merges it when green (see tools/publishing/pull_request.py).

Everything lives in the day folder: solution/ (code), output/ (PLAN.md, AGENT_LOG.md, answers,
attempts, emails/). input/ is git-ignored, so puzzle text, examples and the input never leave the
machine. On failure only the e-mail is committed. Every commit passes aoc-guard first: anything
blocked is unstaged and reported, and nothing is pushed.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from whenever import Instant

from config.settings import project_root, settings
from tools.clock import file_stamp
from tools.day_files import day_dir, output_dir
from tools.process import Completed, run_in_root
from tools.publishing import agent_log, guard
from tools.publishing.pull_request import PublishError, branch_name, open_pull_request
from tools.runtime import python_executable


def _git(*arguments: str) -> Completed:
    return run_in_root([settings().publishing.git, *arguments])


def _first_line(completed: Completed) -> str:
    lines = completed.stdout.strip().splitlines()
    return lines[0] if lines else "(no output)"


def _relative(path_text: object) -> str:
    return str(path_text).replace(f"{project_root()}/", "")


def verification(day: int) -> str:
    """Fresh `aoc-check` and `aoc-lint` lines for the day."""
    check = _first_line(run_in_root([python_executable(), "-m", "tools.verify.check", str(day)]))
    solution_folder = _relative(day_dir(day) / "solution")
    lint = _first_line(run_in_root([python_executable(), "-m", "tools.lint.quality", "--no-fix", solution_folder]))
    return f"Verification at publish time:\n  aoc-check: {check}\n  aoc-lint: {lint}"


def archive_email(day: int, subject: str, body: str) -> Path:
    """Save subject + body + verification (no sender/recipient) in output/emails; returns the file."""
    emails = output_dir(day) / settings().paths.emails_dir
    emails.mkdir(parents=True, exist_ok=True)
    archived = emails / f"{file_stamp(Instant.now())}.md"
    archived.write_text(agent_log.scrub(f"# {subject}\n\n```\n{body}\n\n{verification(day)}\n```\n"))
    return archived


def has_archived_email(day: int) -> bool:
    """True once an unattended run of the day finished: every such run archives an e-mail in output/emails."""
    return any((output_dir(day) / settings().paths.emails_dir).glob("*.md"))


def _is_name(text: str) -> bool:
    letters = "".join(char for char in text if char not in "_.-")
    return bool(text) and (not letters or letters.isalnum())


class NotGitHubRemoteError(ValueError):
    """A remote URL that does not name a GitHub `owner/name` repository."""


def github_repo(remote_url: str) -> str:
    """`owner/name` of a GitHub remote URL (https or ssh, with or without .git); NotGitHubRemoteError otherwise."""
    _, host, after_host = remote_url.partition("github.com")
    owner, slash, name_with_suffix = after_host[1:].partition("/")
    name = name_with_suffix.removesuffix(".git") or name_with_suffix
    on_github = bool(host) and after_host[:1] in {":", "/"}
    if not (on_github and slash and _is_name(owner) and _is_name(name)):
        raise NotGitHubRemoteError(f"expected a github.com/<owner>/<name> remote, got {remote_url!r}")
    return f"{owner}/{name}"


def commit_and_open_pull_request(day: int, paths: list[str], message: str, body_file: Path) -> str:
    """Stage `paths`, guard them, commit, and open a PR described by `body_file`; a one-line status."""
    publishing = settings().publishing
    _git("add", "--", *paths)
    findings, _checked = guard.scan()
    if findings:
        _git("reset", "-q", "--", *paths)
        shown = "; ".join(map(str, findings[: publishing.shown_findings]))
        return f"NOT published, aoc-guard blocked {len(findings)} finding(s): {shown}"
    committed = _git("commit", "-q", "-m", message, "-m", publishing.trailer)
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
        return commit_and_open_pull_request(day, [_relative(archived)], message, archived)
    (output_dir(day) / "AGENT_LOG.md").write_text(agent_log.render(day, runs))
    return commit_and_open_pull_request(day, [_relative(day_dir(day))], message, archived)


def main() -> None:
    """CLI entry point: commit and push days/dayNN as it is now."""
    parser = argparse.ArgumentParser(prog="aoc-publish", description="Commit and push days/dayNN as it is now.")
    parser.add_argument("day", type=int)
    day: int = parser.parse_args().day
    plan = output_dir(day) / "PLAN.md"
    print(commit_and_open_pull_request(day, [_relative(day_dir(day))], f"day {day:02d}: manual update", plan))


if __name__ == "__main__":
    main()
