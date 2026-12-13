"""The unattended pipeline, its e-mail and its schedule."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import NonNegativeFloat, PositiveFloat, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from config.sections.solving import Section


class PipelineSettings(Section):
    """advent-of-code-nightly: models, budgets, rounds and what the headless agents may run."""

    plan_model: str = "claude-opus-5-5"
    impl_model: str = "claude-sonnet-5-5"
    review_model: str = "claude-sonnet-5-5"
    claude_bin: Path = Path("~/.local/bin/claude")
    budget_usd: PositiveFloat = 3
    claude_timeout_s: PositiveFloat = 2400
    grace_hours: NonNegativeFloat = 23.5
    max_rounds: PositiveInt = 4
    max_submits: PositiveInt = 3
    planner_opinions: PositiveInt = 2
    rate_limit_sleep_s: PositiveFloat = 65
    excerpt_chars: PositiveInt = 400
    package_detail_chars: PositiveInt = 300
    claude_error_tail_chars: PositiveInt = 500
    subject_reason_chars: PositiveInt = 70
    subject_package_chars: PositiveInt = 63
    crash_trace_lines: PositiveInt = 30
    plan_commands: tuple[str, ...] = ("/day {day}", "/part2 {day}")
    impl_command: str = "/impl {day} {part}"
    pre_submit_check_flags: tuple[str, ...] = ("--diff",)
    test_plan_command: str = "/testplan {day}"
    test_command: str = "/tests {day}"
    suite_timeout_s: PositiveFloat = 900
    suite_failures_shown: PositiveInt = 5
    review_rounds: PositiveInt = 2
    review_snapshot_suffixes: tuple[str, ...] = (".py", ".md", ".json", ".txt")
    review_snapshot_skipped: tuple[str, ...] = ("input", "__pycache__", "emails")
    review_unchanged: str = "(the fixer changed nothing)"
    gate_command: tuple[str, ...] = ("prek", "run", "--all-files")
    gate_timeout_s: PositiveFloat = 1800
    gate_output_chars: PositiveInt = 4000
    findings_shown: PositiveInt = 10
    review_tools: tuple[str, ...] = ("Read", "Glob", "Grep")
    review_denied_tools: tuple[str, ...] = ("Edit", "Write", "NotebookEdit", "Bash")
    need_package_marker: str = "NEED PACKAGE:"
    package_request_prefix: str = "PACKAGE REQUEST: "
    closing_star_note: str = (
        "Part 2: the closing star. The event's last day has no part 2 puzzle: Advent of Code gives this star once "
        "every other star is earned, so claim it on the site."
    )
    vocabulary_heading: str = "## Vocabulary"
    vocabulary_entry_prefix: str = "- `"
    next_section: str = "\n## "
    allowed_tools: tuple[str, ...] = (
        "Read",
        "Edit",
        "Write",
        "Glob",
        "Grep",
        "Bash(uv run advent-of-code-check:*)",
        "Bash(uv run advent-of-code-measure-scaling:*)",
        "Bash(uv run advent-of-code-input-stats:*)",
        "Bash(uv run advent-of-code-explore-input:*)",
        "Bash(uv run advent-of-code-lint:*)",
        "Bash(uv run advent-of-code-test:*)",
        "Bash(uv run advent-of-code-mutation-test:*)",
        "Bash(uv run advent-of-code-remove:*)",
    )
    denied_tools: tuple[str, ...] = (
        "Bash(uv add:*)",
        "Bash(uv pip:*)",
        "Bash(uv sync:*)",
        "Bash(pip:*)",
        "Bash(pip3:*)",
        "Bash(python3 -m pip:*)",
        "Bash(brew:*)",
        "Bash(npm:*)",
        "Edit(pyproject.toml)",
        "Edit(uv.lock)",
    )


class SmtpSecurity(StrEnum):
    """How the SMTP connection is encrypted: implicit TLS from the start (port 465) or STARTTLS (port 587)."""

    SSL = "ssl"
    STARTTLS = "starttls"


class MailSettings(Section):
    """SMTP delivery. Values here (from .env) win over the ones in the optional external `env_file`."""

    env_file: Path = Path("~/.config/advent-of-code/smtp.env")
    smtp_host: str = "smtp.gmail.com"
    smtp_port: PositiveInt = 465
    security: SmtpSecurity = SmtpSecurity.SSL
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    mail_to: str = ""
    mail_from: str = ""
    timeout_s: PositiveFloat = 60


class ScheduleSettings(Section):
    """The launchd job: 05:30 local time is 23:30 Advent of Code time, after the human head start."""

    label: str = "com.advent-of-code.nightly"
    hour: int = 5
    minute: int = 30
    launch_agents: Path = Path("~/Library/LaunchAgents")
    extra_search_path: tuple[str, ...] = ("/opt/homebrew/bin", "/usr/bin", "/bin")


class SmtpFile(BaseSettings):
    """The optional external dotenv file (and process environment) with unprefixed SMTP_* / MAIL_* keys.

    Only the keys actually set count (`model_fields_set`), so the defaults are never read; a missing file sets
    nothing. A port that is set must be a valid one.
    """

    model_config = SettingsConfigDict(env_prefix="", extra="ignore", frozen=True)

    smtp_host: str = ""
    smtp_port: PositiveInt = 465
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    mail_to: str = ""
    mail_from: str = ""

    def __init__(self, env_file: Path) -> None:
        """Read `env_file` (a dotenv file outside the repo) and the process environment."""
        super().__init__(_env_file=env_file)
