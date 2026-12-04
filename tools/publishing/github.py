"""Publish a day to GitHub: solution, plan and agent log on success, the status e-mail always.

usage: aoc-publish DAY   (manual re-publish of days/dayNN after hand edits)

Everything lives in the day folder: solution/ (code), output/ (PLAN.md, AGENT_LOG.md, answers,
attempts, emails/). input/ is git-ignored, so puzzle text, examples and the input never leave the
machine. On failure only the e-mail is committed. Every commit passes aoc-guard first: anything
blocked is unstaged and reported, and nothing is pushed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import subprocess

from config.settings import project_root, settings
from tools.common import day_dir, output_dir
from tools.publishing import agent_log, guard
from tools.runtime import python_executable


def _run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(command), cwd=project_root(), capture_output=True, text=True, check=False)


def _git(*arguments: str) -> subprocess.CompletedProcess[str]:
    return _run(settings().publishing.git, *arguments)


def _first_line(completed: subprocess.CompletedProcess[str]) -> str:
    lines = completed.stdout.strip().splitlines()
    return lines[0] if lines else "(no output)"


def _relative(path_text: object) -> str:
    return str(path_text).replace(f"{project_root()}/", "")


def verification(day: int) -> str:
    """Fresh `aoc-check` and `aoc-lint` lines for the day."""
    check = _first_line(_run(python_executable(), "-m", "tools.verify.check", str(day)))
    solution_folder = _relative(day_dir(day) / "solution")
    lint = _first_line(_run(python_executable(), "-m", "tools.lint.quality", "--no-fix", solution_folder))
    return f"Verification at publish time:\n  aoc-check: {check}\n  aoc-lint: {lint}"


def archive_email(day: int, subject: str, body: str) -> str:
    """Save subject + body + verification (no sender/recipient) in output/emails; returns the repo path."""
    emails = output_dir(day) / settings().paths.emails_dir
    emails.mkdir(parents=True, exist_ok=True)
    archived = emails / f"{dt.datetime.now():%Y%m%d-%H%M%S}.md"
    archived.write_text(agent_log.scrub(f"# {subject}\n\n```\n{body}\n\n{verification(day)}\n```\n"))
    return _relative(archived)


def _is_name(text: str) -> bool:
    letters = "".join(char for char in text if char not in "_.-")
    return bool(text) and (not letters or letters.isalnum())


def github_repo(remote_url: str) -> str:
    """`owner/name` of a GitHub remote URL (https or ssh, with or without .git), or "" for any other remote."""
    _, host, after_host = remote_url.partition("github.com")
    if not host or after_host[:1] not in {":", "/"}:
        return ""
    owner, slash, name_with_suffix = after_host[1:].partition("/")
    name = name_with_suffix.removesuffix(".git") or name_with_suffix
    return f"{owner}/{name}" if slash and _is_name(owner) and _is_name(name) else ""


def _commit_link() -> str:
    sha = _git("rev-parse", "HEAD").stdout.strip()
    repo = github_repo(_git("remote", "get-url", "origin").stdout.strip())
    return f"https://github.com/{repo}/commit/{sha}" if repo else sha


def commit_and_push(paths: list[str], message: str) -> str:
    """Stage `paths`, guard them, commit and push; returns a one-line status for the email."""
    publishing = settings().publishing
    _git("add", "--", *paths)
    findings, _checked = guard.scan()
    if findings:
        _git("reset", "-q", "--", *paths)
        shown = "; ".join(map(str, findings[: publishing.shown_findings]))
        return f"NOT published, aoc-guard blocked {len(findings)} finding(s): {shown}"
    committed = _git("commit", "-q", "-m", message, "-m", publishing.trailer)
    if committed.returncode:
        return f"NOT published, git commit failed: {committed.stderr.strip() or committed.stdout.strip()}"
    pushed = _git("push", "-q", "origin", "HEAD")
    if pushed.returncode:
        return f"committed locally, push failed: {pushed.stderr.strip()[: publishing.push_error_chars]}"
    return f"published: {_commit_link()}"


def publish_day(day: int, subject: str, body: str, runs: list[agent_log.RunRecord], *, solved: bool) -> str:
    """Archive the e-mail; on success also the day's solution and outputs. Returns the status line."""
    archived = archive_email(day, subject, body)
    if not solved:
        return commit_and_push([archived], f"day {day:02d}: {subject}")
    (output_dir(day) / "AGENT_LOG.md").write_text(agent_log.render(day, runs))
    return commit_and_push([_relative(day_dir(day))], f"day {day:02d}: {subject}")


def main() -> None:
    """CLI entry point: commit and push days/dayNN as it is now."""
    parser = argparse.ArgumentParser(prog="aoc-publish", description="Commit and push days/dayNN as it is now.")
    parser.add_argument("day", type=int)
    day: int = parser.parse_args().day
    print(commit_and_push([_relative(day_dir(day))], f"day {day:02d}: manual update"))


if __name__ == "__main__":
    main()
