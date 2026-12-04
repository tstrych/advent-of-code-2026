"""Block a commit that would publish a secret, personal data or AoC puzzle/input text.

usage: aoc-guard [--all]
  default: checks what is staged (git index); --all: every tracked and staged file.

Blocks:
  - forbidden paths: inputs, puzzle text, puzzle examples, env files, local config, logs, hook state
  - the real secret values on this machine: AoC session cookie, SMTP user/password, recipients,
    the global git e-mail
  - secret-shaped text: long hex tokens, private keys, `password=`/`token=`-style assignments
  - absolute home paths and e-mail addresses other than noreply/example ones
Findings name the file, line and rule, never the matched text.
"""

from __future__ import annotations

import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass

from tools.aoc import api
from tools.common import ROOT
from tools.ops import notify

FORBIDDEN_PATHS = (
    "days/*/input/*",
    "days/*/input.txt",
    "days/*/puzzle.md",
    "days/*/example*.txt",
    "*.env",
    ".env*",
    ".aoc-auto.json",
    "logs/*",
    ".claude/state.json",
    ".claude/settings.local.json",
    "*.pem",
    "*.key",
)
HASH_FILES = frozenset(("uv.lock",))
MIN_SECRET_LENGTH = 6
SMTP_SECRET_KEYS = ("SMTP_USER", "SMTP_PASSWORD", "MAIL_TO", "MAIL_FROM")
ALLOWED_MAIL_DOMAINS = ("users.noreply.github.com", "anthropic.com", "example.com")
PATTERNS = (
    ("hex token", re.compile(r"\b[0-9a-fA-F]{40,}\b")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "credential assignment",
        re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key|session)\s*[=:]\s*['\"]?[\w/+\-]{12,}"),
    ),
    ("home path", re.compile(r"/(?:Users|home)/[^/\s\"'`]+")),
)
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")


@dataclass(frozen=True)
class Finding:
    """One blocked line: where and which rule, never the matched text."""

    path: str
    line: int
    rule: str

    def __str__(self) -> str:
        """`path:line rule`."""
        return f"{self.path}:{self.line} {self.rule}"


def _git(*arguments: str) -> str:
    command = ["git", *arguments]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return completed.stdout


def known_secrets() -> list[str]:
    """This machine's real secret values (never printed)."""
    git_email = _git("config", "--global", "user.email").strip()
    candidates = [api.find_session() or "", git_email]
    smtp = notify.smtp_settings()
    candidates.extend(smtp.get(key, "") for key in SMTP_SECRET_KEYS)
    return [secret for secret in candidates if len(secret) >= MIN_SECRET_LENGTH]


def _files(*, check_all: bool) -> list[str]:
    staged = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR").split()
    if not check_all:
        return staged
    return sorted(set(staged) | set(_git("ls-files").split()))


def _read_staged_or_tracked(path: str, *, check_all: bool) -> str:
    if check_all and (ROOT / path).is_file():
        return (ROOT / path).read_text(errors="replace")
    return _git("show", f":{path}")


def _line_findings(path: str, number: int, text: str, secrets: list[str]) -> list[Finding]:
    found = [Finding(path, number, "known secret value") for secret in secrets if secret in text]
    found.extend(Finding(path, number, rule) for rule in _pattern_hits(path, text))
    found.extend(
        Finding(path, number, "e-mail address")
        for match in EMAIL.finditer(text)
        if not match.group(1).lower().endswith(ALLOWED_MAIL_DOMAINS)
    )
    return found


def _pattern_hits(path: str, text: str) -> list[str]:
    exempt = {"hex token"} if path in HASH_FILES else set()
    return [rule for rule, pattern in PATTERNS if rule not in exempt and pattern.search(text)]


def _file_findings(path: str, secrets: list[str], *, check_all: bool) -> list[Finding]:
    lines = _read_staged_or_tracked(path, check_all=check_all).splitlines()
    found: list[Finding] = []
    for number, text in enumerate(lines, start=1):
        found.extend(_line_findings(path, number, text, secrets))
    return found


def scan(*, check_all: bool = False) -> tuple[list[Finding], int]:
    """Findings for the staged (or all) files, and how many files were checked."""
    secrets = known_secrets()
    paths = _files(check_all=check_all)
    findings = [
        Finding(path, 0, "forbidden file")
        for path in paths
        if any(fnmatch.fnmatch(path, pattern) for pattern in FORBIDDEN_PATHS)
    ]
    for path in paths:
        findings.extend(_file_findings(path, secrets, check_all=check_all))
    return findings, len(paths)


def main() -> None:
    """CLI entry point: exit 1 when anything is blocked."""
    findings, checked = scan(check_all="--all" in sys.argv)
    if not findings:
        print(f"aoc-guard: clean ({checked} files)")
        return
    print(f"aoc-guard: BLOCKED, {len(findings)} finding(s)")
    print("\n".join(map(str, findings)))
    sys.exit(1)


if __name__ == "__main__":
    main()
