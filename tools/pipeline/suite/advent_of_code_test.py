"""Run `advent-of-code-test N` as a subprocess and read the tests.json it writes."""

from __future__ import annotations

from config.settings import settings
from tools.commands import day_tests_command
from tools.day_files import output_files
from tools.kinds import SuiteSummary, load_summary
from tools.pipeline.suite.outcome import empty_summary
from tools.process import Expired, run_in_root_within


def run_advent_of_code_test(day: int) -> SuiteSummary:
    """Run `advent-of-code-test N` from scratch; red when it times out, exits non-zero or writes no tests.json."""
    output_files(day).tests_summary.unlink(missing_ok=True)
    command = day_tests_command(day)
    timeout = settings().pipeline.suite_timeout_s
    completed = run_in_root_within(command, timeout)
    if isinstance(completed, Expired):
        return empty_summary(f"advent-of-code-test {day} timed out after {timeout:.0f}s")
    try:
        summary = load_summary(day)
    except FileNotFoundError:
        tail = completed.output.strip()[-settings().pipeline.excerpt_chars :]
        return empty_summary(f"advent-of-code-test {day} wrote no tests.json: {tail}")
    return {**summary, "green": summary["green"] and completed.succeeded}
