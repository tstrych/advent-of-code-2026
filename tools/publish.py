"""Publish a day to GitHub: code, plan, results and agent log on success, the status email always.

usage: aoc-publish DAY   (manual re-publish of days/dayNN after hand edits)

On success it commits days/dayNN (`.gitignore` keeps puzzle text, examples and the input out) and the
e-mail archive; on failure only the e-mail archive. Every commit passes aoc-guard first: anything
blocked is unstaged and reported, and nothing is pushed.
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys

from tools import agent_log, secret_guard
from tools.common import ROOT, day_dir

EMAIL_ARCHIVE = ROOT / "reports" / "emails"
TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
REMOTE = re.compile(r"github\.com[:/](?P<repo>[\w.-]+/[\w.-]+?)(?:\.git)?$")
SHOWN_FINDINGS = 3
PUSH_ERROR_CHARS = 200


def _run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(command), cwd=ROOT, capture_output=True, text=True, check=False)


def _first_line(completed: subprocess.CompletedProcess[str]) -> str:
    lines = completed.stdout.strip().splitlines()
    return lines[0] if lines else "(no output)"


def archive_email(day: int, subject: str, body: str) -> str:
    """Save subject + body (no sender/recipient) under reports/emails; returns the repo-relative path."""
    EMAIL_ARCHIVE.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    archived = EMAIL_ARCHIVE / f"day{day:02d}-{stamp}.md"
    archived.write_text(agent_log.scrub(f"# {subject}\n\n```\n{body}\n```\n"))
    return str(archived.relative_to(ROOT))


def write_day_files(day: int, body: str, runs: list[agent_log.RunRecord]) -> None:
    """RESULTS.md (report + fresh verification) and AGENT_LOG.md in the day folder."""
    folder = day_dir(day)
    check = _first_line(_run(sys.executable, "-m", "tools.check", str(day)))
    relative_folder = str(folder.relative_to(ROOT))
    lint = _first_line(_run(sys.executable, "-m", "tools.quality", "--no-fix", relative_folder))
    verification = f"## Verification (re-run at publish time)\n\n- `aoc-check`: {check}\n- `aoc-lint`: {lint}\n"
    report = f"# Day {day} results\n\n```\n{body}\n```\n\n{verification}"
    (folder / "RESULTS.md").write_text(agent_log.scrub(report))
    (folder / "AGENT_LOG.md").write_text(agent_log.render(day, runs))


def _commit_link() -> str:
    sha = _run("git", "rev-parse", "HEAD").stdout.strip()
    remote = REMOTE.search(_run("git", "remote", "get-url", "origin").stdout.strip())
    return f"https://github.com/{remote.group('repo')}/commit/{sha}" if remote else sha


def commit_and_push(paths: list[str], message: str) -> str:
    """Stage `paths`, guard them, commit and push; returns a one-line status for the email."""
    _run("git", "add", "--", *paths)
    findings, _checked = secret_guard.scan()
    if findings:
        _run("git", "reset", "-q", "--", *paths)
        shown = "; ".join(map(str, findings[:SHOWN_FINDINGS]))
        return f"NOT published, aoc-guard blocked {len(findings)} finding(s): {shown}"
    committed = _run("git", "commit", "-q", "-m", message, "-m", TRAILER)
    if committed.returncode:
        return f"NOT published, git commit failed: {committed.stderr.strip() or committed.stdout.strip()}"
    pushed = _run("git", "push", "-q", "origin", "HEAD")
    if pushed.returncode:
        return f"committed locally, push failed: {pushed.stderr.strip()[:PUSH_ERROR_CHARS]}"
    return f"published: {_commit_link()}"


def publish_day(day: int, subject: str, body: str, runs: list[agent_log.RunRecord], *, solved: bool) -> str:
    """Archive the e-mail; on success also the day's files. Returns the status line."""
    paths = [archive_email(day, subject, body)]
    if solved:
        write_day_files(day, body, runs)
        paths.append(str(day_dir(day).relative_to(ROOT)))
    return commit_and_push(paths, f"day {day:02d}: {subject}")


def main() -> None:
    """CLI entry point: commit and push days/dayNN as it is now."""
    if len(sys.argv) < 2:
        sys.exit("usage: aoc-publish DAY")
    day = int(sys.argv[1])
    folder = str(day_dir(day).relative_to(ROOT))
    print(commit_and_push([folder], f"day {day:02d}: manual update"))


if __name__ == "__main__":
    main()
