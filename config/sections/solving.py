"""Solving a day: where things live, the event and its clock, and the limits every solution run is held to."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, PositiveFloat, PositiveInt, SecretStr


class Section(BaseModel):
    """Base of every section: frozen and strict about unknown keys."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class PathSettings(Section):
    """Folder and file names, relative to the project root."""

    days: str = "days"
    logs: str = "logs"
    templates: str = "tools/template"
    input_folder: str = "input"
    solution_folder: str = "solution"
    output_folder: str = "output"
    puzzle_file: str = "puzzle.md"
    input_file: str = "input.txt"
    solve_file: str = "solve.py"
    explore_file: str = "explore.py"
    answers_file: str = "answers.json"
    attempts_file: str = "attempts.json"
    plan_file: str = "PLAN.md"
    agent_log_file: str = "AGENT_LOG.md"
    emails_dir: str = "emails"
    answer_files: tuple[str, ...] = ("example1.txt", "input.txt")
    auto_log: str = "auto.log"
    usage_log: str = "usage.jsonl"
    hook_state: str = ".claude/hook-state.json"
    tests_summary: str = "tests.json"
    day_tests: str = "tests"


class WebsiteSettings(Section):
    """The Advent of Code event and its HTTP API."""

    year: PositiveInt = 2026
    first_day: PositiveInt = 1
    last_day: PositiveInt = 12
    month: PositiveInt = 12
    utc_offset_hours: int = -5
    user_agent: str = "personal-advent-of-code-helper (python urllib)"
    session: SecretStr = SecretStr("")
    session_file: Path = Path("~/.config/advent-of-code/session")
    keychain_service: str = "advent-of-code-session"
    keychain_tool: str = "security"
    http_timeout_s: PositiveFloat = 30
    http_attempts: PositiveInt = 3
    http_retry_wait_s: PositiveFloat = 30
    accepted_answer_opening: str = "Your puzzle answer was <code>"
    accepted_answer_closing: str = "</code>"
    chars_per_token: PositiveInt = 4


class LimitSettings(Section):
    """The hard budgets of a solution run and how much of an error is kept."""

    part_timeout_s: PositiveFloat = 60
    example_hang_timeout_s: PositiveFloat = 10
    diff_timeout_s: PositiveFloat = 60
    error_tail_lines: PositiveInt = 3
    error_max_chars: PositiveInt = 300
    recursion_limit: PositiveInt = 100_000
    diff_cases: PositiveInt = 200
    diff_seed: int = 1
    note_max_chars: PositiveInt = 400


class VerifySettings(Section):
    """Output caps of the input explore/stats commands and the thresholds of advent-of-code-measure-scaling."""

    explore_max_lines: PositiveInt = 40
    explore_max_chars: PositiveInt = 4000
    explore_render_width: PositiveInt = 110
    peek_max_blocks: PositiveInt = 12
    peek_listed_charset_limit: PositiveInt = 40
    peek_max_charset: PositiveInt = 80
    peek_max_char_counts: PositiveInt = 12
    peek_max_line: PositiveInt = 120
    scale_log_safe_min_s: PositiveFloat = 1e-6
    scale_noise_s: PositiveFloat = 0.005
    scale_acceleration_min_slope: PositiveFloat = 1.5
    scale_acceleration_ratio: PositiveFloat = 1.5
    scale_min_fit_points: PositiveInt = 2


class ParallelSettings(Section):
    """lib.parallel.pmap sizing."""

    workers_when_cpu_count_unknown: PositiveInt = 4
    chunks_per_worker: PositiveInt = 4


class ClockSettings(Section):
    """How tools/clock.py writes and reads moments (whenever patterns, always UTC when written)."""

    log_pattern: str = "YYYY-MM-DD HH:mm:ssXXX"
    file_pattern: str = "YYYYMMDD-HHmmss"
