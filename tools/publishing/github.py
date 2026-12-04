"""Publish a day to GitHub: solution, plan and agent log on success, the status e-mail always.

usage: aoc-publish DAY   (manual re-publish of days/dayNN after hand edits)

Everything lives in the day folder: solution/ (code), output/ (PLAN.md, AGENT_LOG.md, answers,
attempts, emails/). input/ is git-ignored, so puzzle text, examples and the input never leave the
machine. On failure only the e-mail is committed. Every commit passes aoc-guard first: anything
blocked is unstaged and reported, and nothing is pushed.
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys

from tools.common import EMAILS_DIR, ROOT, day_dir, output_dir
from tools.publishing import agent_log, guard

TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
REMOTE = re.compile(r"github\.com[:/](?P<repo>[\w.-]+/[\w.-]+?)(?:\.git)?$")
SHOWN_FINDINGS = 3
GIT = "git"
PUSH_ERROR_CHARS = 200


def _run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(command), cwd=ROOT, capture_output=True, text=True, check=False)


def _first_line(completed: subprocess.CompletedProcess[str]) -> str:
    lines = completed.stdout.strip().splitlines()
    return lines[0] if lines else "(no output)"


def _relative(path_text: object) -> str:
    return str(path_text).replace(f"{ROOT}/", "")


def verification(day: int) -> str:
    """Fresh `aoc-check` and `aoc-lint` lines for the day."""
    check = _first_line(_run(sys.executable, "-m", "tools.verify.check", str(day)))
    solution_folder = _relative(day_dir(day) / "solution")
    lint = _first_line(_run(sys.executable, "-m", "tools.lint.quality", "--no-fix", solution_folder))
    return f"Verification at publish time:\n  aoc-check: {check}\n  aoc-lint: {lint}"


def archive_email(day: int, subject: str, body: str) -> str:
    """Save subject + body + verification (no sender/recipient) in output/emails; returns the repo path."""
    emails = output_dir(day) / EMAILS_DIR
    emails.mkdir(parents=True, exist_ok=True)
    archived = emails / f"{dt.datetime.now():%Y%m%d-%H%M%S}.md"
    archived.write_text(agent_log.scrub(f"# {subject}\n\n```\n{body}\n\n{verification(day)}\n```\n"))
    return _relative(archived)


def _commit_link() -> str:
    sha = _run(GIT, "rev-parse", "HEAD").stdout.strip()
    remote = REMOTE.search(_run(GIT, "remote", "get-url", "origin").stdout.strip())
    return f"https://github.com/{remote.group('repo')}/commit/{sha}" if remote else sha


def commit_and_push(paths: list[str], message: str) -> str:
    """Stage `paths`, guard them, commit and push; returns a one-line status for the email."""
    _run(GIT, "add", "--", *paths)
    findings, _checked = guard.scan()
    if findings:
        _run(GIT, "reset", "-q", "--", *paths)
        shown = "; ".join(map(str, findings[:SHOWN_FINDINGS]))
        return f"NOT published, aoc-guard blocked {len(findings)} finding(s): {shown}"
    committed = _run(GIT, "commit", "-q", "-m", message, "-m", TRAILER)
    if committed.returncode:
        return f"NOT published, git commit failed: {committed.stderr.strip() or committed.stdout.strip()}"
    pushed = _run(GIT, "push", "-q", "origin", "HEAD")
    if pushed.returncode:
        return f"committed locally, push failed: {pushed.stderr.strip()[:PUSH_ERROR_CHARS]}"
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
    if len(sys.argv) < 2:
        sys.exit("usage: aoc-publish DAY")
    day = int(sys.argv[1])
    print(commit_and_push([_relative(day_dir(day))], f"day {day:02d}: manual update"))


if __name__ == "__main__":
    main()
