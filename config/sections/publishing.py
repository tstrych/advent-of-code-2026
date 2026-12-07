"""GitHub publishing, the secret guard and the curated agent logs."""

from __future__ import annotations

from pathlib import Path

from pydantic import PositiveInt

from config.sections.solving import Section


class PublishingSettings(Section):
    """Commits made by the pipeline: one branch and pull request per published run, merged by CI when green."""

    git: str = "git"
    gh: str = "gh"
    remote: str = "origin"
    base_branch: str = "master"
    branch_prefix: str = "day/"
    trailer: str = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
    shown_findings: PositiveInt = 3
    park_message: str = "advent-of-code-park: unpublished days set aside while publishing"
    push_error_chars: PositiveInt = 200


class GuardSettings(Section):
    """advent-of-code-secret-guard: what may never be committed.

    Paths are fnmatch globs; `days/*/input.txt`, `puzzle.md` and `example*.txt` directly in a day folder are
    still refused because .gitignore only covers days/*/input/, so a puzzle file saved one level too high would
    otherwise be committable. `patterns` are regular expressions, compiled by the guard.
    """

    forbidden_paths: tuple[str, ...] = (
        "days/*/input/*",
        "days/*/input.txt",
        "days/*/puzzle.md",
        "days/*/example*.txt",
        "*.env",
        ".env",
        ".env.*",
        "logs/*",
        ".claude/hook-state.json",
        ".claude/settings.local.json",
        "*.pem",
        "*.key",
    )
    committable_paths: tuple[str, ...] = (".env.example",)
    fixture_paths: tuple[str, ...] = ("tests/tools/test_guard.py", "tests/tools/test_text.py")
    hash_files: tuple[str, ...] = ("uv.lock", ".github/workflows/*.yml")
    min_secret_length: PositiveInt = 6
    allowed_mail_domains: tuple[str, ...] = ("users.noreply.github.com", "anthropic.com", "example.com")
    patterns: tuple[tuple[str, str], ...] = (
        ("hex token", r"\b[0-9a-fA-F]{40,}\b"),
        ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        (
            "credential assignment",
            r"(?i)\b(password|passwd|secret|token|api[_-]?key|session)\s*[=:]\s*['\"]?[\w/+\-]{12,}",
        ),
        ("home path", r"/(?:Users|home)/[^/\s\"'`]+"),
    )
    email_pattern: str = r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)"
    quote_chars: PositiveInt = 120
    quote_checked_paths: tuple[str, ...] = (
        "days/*/output/PLAN.md",
        "days/*/output/AGENT_LOG.md",
        "days/*/output/emails/*.md",
        "days/*/tests/*.py",
        "days/*/solution/*.py",
    )


class AgentLogSettings(Section):
    """Curated AGENT_LOG.md built from Claude Code transcripts."""

    transcripts: Path = Path("~/.claude/projects")
    prompt_chars: PositiveInt = 1200
    message_chars: PositiveInt = 1500
    target_chars: PositiveInt = 160
    error_chars: PositiveInt = 140
    target_keys: tuple[str, ...] = ("file_path", "command", "pattern", "path", "url")
    line_keys: tuple[str, ...] = ("content", "new_string")
