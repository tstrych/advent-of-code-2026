"""Run `aoc-test N` as a subprocess and read the tests.json it writes."""

from __future__ import annotations

from config.settings import settings
from tools.day_files import output_dir
from tools.kinds import SuiteSummary, load_summary
from tools.pipeline.suite.verdict import empty_summary
from tools.process import Expired, run_in_root_within
from tools.runtime import python_executable


def run_aoc_test(day: int) -> SuiteSummary:
    """Run `aoc-test N` from scratch; red when it times out, exits non-zero or writes no tests.json."""
    (output_dir(day) / settings().paths.tests_summary).unlink(missing_ok=True)
    command = [python_executable(), "-m", "tools.verify.testing", str(day)]
    timeout = settings().pipeline.suite_timeout_s
    completed = run_in_root_within(command, timeout)
    if isinstance(completed, Expired):
        return empty_summary(f"aoc-test {day} timed out after {timeout:.0f}s")
    try:
        summary = load_summary(day)
    except FileNotFoundError:
        tail = completed.output.strip()[-settings().pipeline.excerpt_chars :]
        return empty_summary(f"aoc-test {day} wrote no tests.json: {tail}")
    return {**summary, "green": summary["green"] and completed.succeeded}
