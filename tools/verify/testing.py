"""Run the tests with runtime type checking (beartype), one kind per test (kind_report) and coverage.

usage: advent-of-code-test [PYTEST_ARGS ...]
  the whole suite; coverage of config, lib and tools below settings().testing.repo_coverage_floor fails the run.
usage: advent-of-code-test DAY [PYTEST_ARGS ...]
  days/dayNN/tests/ and days/dayNN/solution/test_*.py, coverage of that day's solution package only (explore.py
  and test modules left out). Writes days/dayNN/output/tests.json and prints one line:
    day02 tests GREEN | unit 4 · functional 3 · smoke 1 | coverage 96%
    day02 tests RED | unit 3/4 | coverage 71% | missing fuzz, property; coverage 71% < 90%; failing a, b (+3 more)
  Green means pytest passed, coverage reached settings().testing.day_coverage_floor and every required kind has
  a passing test. Exit 0 only when green; on a failed run pytest's own report is printed first.
"""

from __future__ import annotations

import argparse
import tempfile
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path

from config.settings import project_root, settings
from tools.day_files import day_tests_dir, solution_dir
from tools.kinds import (
    PuzzleFiles,
    SuiteSummary,
    optional_kind_reasons,
    red_reasons,
    save_summary,
    summary_line,
)
from tools.process import run_attached_with, run_in_root_with
from tools.runtime import exit_with, python_executable
from tools.suite_reports import coverage_shortfalls, read_kind_run, total_coverage


class PytestExit(IntEnum):
    """pytest's exit statuses (pytest.ExitCode), named here so advent-of-code-test runs pytest without importing it."""

    OK = 0
    TESTS_FAILED = 1
    INTERRUPTED = 2
    INTERNAL_ERROR = 3
    USAGE_ERROR = 4
    NO_TESTS_COLLECTED = 5

    @classmethod
    def is_broken(cls, exit_code: int) -> bool:
        """Pytest neither passed nor only had failing tests (those are listed by id): it could not run them."""
        return exit_code not in {cls.OK, cls.TESTS_FAILED}

    @classmethod
    def problem(cls, exit_code: int) -> str:
        """Pytest's exit status by name."""
        names = {status.value: status.name.lower().replace("_", " ") for status in cls}
        return f"pytest {names.get(exit_code, f'exit {exit_code}')}"


def checked_pytest() -> list[str]:
    """The pytest command line with the beartype, kind and random-order plugins loaded.

    A later `-p no:randomly` still turns random order off.
    """
    testing = settings().testing
    return [
        python_executable(),
        "-m",
        "pytest",
        "-p",
        testing.beartype_plugin,
        f"--beartype-packages={testing.type_checked_packages}",
        "-p",
        testing.report_plugin,
        "-p",
        testing.random_order_plugin,
    ]


def day_test_paths(day: int) -> list[str]:
    """The day's test folder (when it exists) and the test modules next to its solution, repo-relative."""
    suite_dir = day_tests_dir(day)
    modules = sorted(solution_dir(day).glob(settings().testing.day_test_files))
    found = (suite_dir, *modules) if suite_dir.is_dir() else tuple(modules)
    return [str(path.relative_to(project_root())) for path in found]


def day_command(day: int, scratch: Path, extra: list[str]) -> list[str]:
    """The command line of one day's tests, writing kind tallies and coverage JSON into `scratch`.

    tests/test_days.py runs with it, limited to this day: the day's examples (acceptance) and accepted answers
    (regression) live there, once for every day.
    """
    testing = settings().testing
    package = solution_dir(day).relative_to(project_root())
    reports = (
        f"--kind-summary={scratch / testing.kind_summary_file}",
        f"--cov={package}",
        f"--cov-report=json:{scratch / testing.coverage_file}",
    )
    answers = (testing.answers_tests, f"{testing.answers_day_option}={day}")
    return [*checked_pytest(), *reports, "-q", *day_test_paths(day), *answers, *extra]


def scratch_root() -> Path:
    """settings().testing.scratch_root inside the project (git-ignored), created when missing."""
    root = project_root() / settings().testing.scratch_root
    root.mkdir(exist_ok=True)
    return root


@dataclass(frozen=True)
class DaySuite:
    """One run of a day's suite, judged: the summary for tests.json, why it is red (none when green), pytest's run."""

    summary: SuiteSummary
    reasons: list[str]
    exit_code: int
    report: str


def day_suite(day: int, extra: list[str]) -> DaySuite:
    """Run the day's suite and judge it: pytest broken, failures, missing kinds, coverage below the floor.

    Reports and coverage data go to a git-ignored scratch folder, so a day run inside the whole advent-of-code-test does
    not combine (and delete) that run's coverage files. Without the private puzzle files (CI) a required kind whose
    tests all skipped still counts. The whole verdict of `advent-of-code-test N`; tests/test_day_suites.py calls it too.
    """
    testing = settings().testing
    with tempfile.TemporaryDirectory(prefix=testing.scratch_prefix, dir=scratch_root()) as scratch_dir:
        scratch = Path(scratch_dir)
        completed = run_in_root_with(day_command(day, scratch, extra), own_coverage_data(scratch))
        kind_run = read_kind_run(scratch / testing.kind_summary_file)
        coverage = total_coverage(scratch / testing.coverage_file)
    summary = SuiteSummary(green=False, kinds=kind_run["kinds"], coverage=coverage, failures=kind_run["failures"])
    reasons = [*red_reasons(summary, PuzzleFiles.of(day)), *optional_kind_reasons(day, summary)]
    if PytestExit.is_broken(completed.status):
        reasons = [PytestExit.problem(completed.status), *reasons]
    summary["green"] = not reasons
    return DaySuite(summary, reasons, completed.status, completed.output.strip())


def run_day_tests(day: int, extra: list[str]) -> bool:
    """Run one day's tests, save output/tests.json, print pytest's report on failure and the one-line verdict."""
    suite = day_suite(day, extra)
    save_summary(day, suite.summary)
    if suite.exit_code and suite.report:
        print(suite.report)
    print(summary_line(day, suite.summary, suite.reasons))
    return suite.summary["green"]


def own_coverage_data(scratch: Path) -> dict[str, str]:
    """COVERAGE_FILE inside `scratch`: a run's coverage files never meet another run's (nested or concurrent)."""
    testing = settings().testing
    return {testing.coverage_data_variable: str(scratch / testing.coverage_data_file)}


def run_whole_suite(pytest_args: list[str]) -> int:
    """The whole suite with the total coverage floor, then every module against its own floor; the exit status."""
    testing = settings().testing
    floors = (f"--cov-fail-under={testing.repo_coverage_floor}", *testing.coverage_options)
    with tempfile.TemporaryDirectory(prefix=testing.scratch_prefix, dir=scratch_root()) as scratch_dir:
        report_path = Path(scratch_dir) / testing.coverage_file
        command = [*checked_pytest(), *floors, f"--cov-report=json:{report_path}", *pytest_args]
        status = run_attached_with(command, own_coverage_data(Path(scratch_dir)))
        shortfalls = coverage_shortfalls(report_path) if report_path.exists() else []
    for shortfall in shortfalls:
        print(f"module coverage: {shortfall}")
    return status or int(bool(shortfalls))


def main() -> None:
    """CLI entry point: the whole suite, or one day's tests when the first argument is a day number."""
    parser = argparse.ArgumentParser(prog="advent-of-code-test", description=__doc__, allow_abbrev=False)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    _, pytest_args = parser.parse_known_args()
    if pytest_args and pytest_args[0].isdecimal():
        green = run_day_tests(int(pytest_args[0]), pytest_args[1:])
        exit_with(0 if green else 1)
    exit_with(run_whole_suite(pytest_args))


if __name__ == "__main__":
    main()
