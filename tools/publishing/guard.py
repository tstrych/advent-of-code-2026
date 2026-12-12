"""Block a commit that would publish a secret, personal data or Advent of Code puzzle/input text.

usage: advent-of-code-secret-guard [--all]
  default: checks what is staged (git index); --all: every tracked and staged file.

Blocks:
  - forbidden paths: inputs, puzzle text, puzzle examples, env files, local config, logs, hook state
    (settings().guard.forbidden_paths; .env.example is committable but still scanned)
  - the real secret values on this machine: Advent of Code session cookie, SMTP user/password, recipients,
    the global git e-mail
  - secret-shaped text: long hex tokens, private keys, `password=`/`token=`-style assignments
  - absolute home paths and e-mail addresses other than noreply/example ones
  - a day's plan, log, e-mails, tests or solution quoting its private puzzle.md verbatim (tools/publishing/quotes.py;
    only while that puzzle.md is present on this machine)
The guard's own test fixtures (settings().guard.fixture_paths) must hold secret-shaped text to test it, so only
the real secret values are looked for in them; their paths are checked like any other.
Findings name the file, line and rule, never the matched text.
"""

from __future__ import annotations

import argparse
import fnmatch
import re
from contextlib import suppress

from config.settings import project_root, settings
from lib.records import Record
from tools.ops import notify
from tools.process import git
from tools.publishing import quotes
from tools.runtime import exit_with
from tools.website import cookie


class LineFinding(Record):
    """One blocked line: where and which rule, never the matched text."""

    path: str
    line: int
    rule: str

    def __str__(self) -> str:
        """`path:line rule`."""
        return f"{self.path}:{self.line} {self.rule}"


class FileFinding(Record):
    """A whole file that may never be committed, whatever it holds."""

    path: str
    rule: str

    def __str__(self) -> str:
        """`path rule`."""
        return f"{self.path} {self.rule}"


type Finding = LineFinding | FileFinding


def known_secrets() -> list[str]:
    """This machine's real secret values (never printed): website session, SMTP login, mail addresses, git e-mail."""
    mail = notify.mail_settings()
    recipients = [address.strip() for address in mail.mail_to.split(",")]
    candidates = [
        git("config", "--global", "user.email").stdout.strip(),
        mail.smtp_user,
        mail.smtp_password.get_secret_value(),
        mail.mail_from,
        *recipients,
    ]
    with suppress(cookie.NoSessionError):
        candidates.append(cookie.find_session())
    return [secret for secret in dict.fromkeys(candidates) if len(secret) >= settings().guard.min_secret_length]


def is_forbidden(path: str) -> bool:
    """True for a path that may never be committed, whatever it contains (committable_paths excepted)."""
    guard = settings().guard
    if any(fnmatch.fnmatch(path, pattern) for pattern in guard.committable_paths):
        return False
    return any(fnmatch.fnmatch(path, pattern) for pattern in guard.forbidden_paths)


def _files(*, check_all: bool) -> list[str]:
    staged = git("diff", "--cached", "--name-only", "--diff-filter=ACMR").stdout.split()
    if not check_all:
        return staged
    return sorted(set(staged) | set(git("ls-files").stdout.split()))


def _read_staged_or_tracked(path: str, *, check_all: bool) -> str:
    tracked = project_root() / path
    if check_all and tracked.is_file():
        return tracked.read_text(errors="replace")
    return git("show", f":{path}").stdout


def _line_findings(path: str, number: int, text: str, secrets: list[str]) -> list[LineFinding]:
    found = [LineFinding(path=path, line=number, rule="known secret value") for secret in secrets if secret in text]
    guard = settings().guard
    if any(fnmatch.fnmatch(path, pattern) for pattern in guard.fixture_paths):
        return found
    found.extend(
        LineFinding(
            path=path,
            line=number,
            rule=rule,
        )
        for rule in _pattern_hits(path, text)
    )
    found.extend(
        LineFinding(path=path, line=number, rule="e-mail address")
        for match in re.finditer(guard.email_pattern, text)
        if not match.group(1).lower().endswith(guard.allowed_mail_domains)
    )
    return found


def _pattern_hits(path: str, text: str) -> list[str]:
    guard = settings().guard
    hashes_expected = any(fnmatch.fnmatch(path, pattern) for pattern in guard.hash_files)
    exempt = {"hex token"} if hashes_expected else set()
    checked = [(rule, pattern) for rule, pattern in guard.patterns if rule not in exempt]
    return [rule for rule, pattern in checked if re.search(pattern, text)]


def _file_findings(path: str, secrets: list[str], *, check_all: bool) -> list[LineFinding]:
    lines = _read_staged_or_tracked(path, check_all=check_all).splitlines()
    found: list[LineFinding] = []
    for number, text in enumerate(lines, start=1):
        found.extend(_line_findings(path, number, text, secrets))
    return found


def scan(*, check_all: bool = False) -> tuple[list[Finding], int]:
    """Findings for the staged (or all) files, and how many files were checked."""
    secrets = known_secrets()
    paths = _files(check_all=check_all)
    findings: list[Finding] = [FileFinding(path=path, rule="forbidden file") for path in paths if is_forbidden(path)]
    day_files = [path for path in paths if quotes.is_checked(path)]
    findings.extend(
        FileFinding(path=path, rule="puzzle text quoted")
        for path in day_files
        if quotes.copies_puzzle(path, _read_staged_or_tracked(path, check_all=check_all))
    )
    for path in paths:
        findings.extend(_file_findings(path, secrets, check_all=check_all))
    return findings, len(paths)


def main() -> None:
    """CLI entry point: exit 1 when anything is blocked."""
    parser = argparse.ArgumentParser(
        prog="advent-of-code-secret-guard", description="Block commits of secrets and puzzle material."
    )
    parser.add_argument("--all", action="store_true", help="check every tracked and staged file, not only staged")
    findings, checked = scan(check_all=parser.parse_args().all)
    if not findings:
        print(f"advent-of-code-secret-guard: clean ({checked} files)")
        return
    print(f"advent-of-code-secret-guard: BLOCKED, {len(findings)} finding(s)")
    print("\n".join(map(str, findings)))
    exit_with(1)


if __name__ == "__main__":
    main()
