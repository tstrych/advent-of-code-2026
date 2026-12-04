"""Run the test suite with runtime type checking and coverage.

usage: aoc-test [PYTEST_ARGS ...]
  runs pytest with every annotation in lib/, tools/ and days/ checked at runtime (beartype) and a
  coverage report for lib/ and tools/; extra arguments go to pytest unchanged, its exit code is ours.
"""

from __future__ import annotations

import subprocess
import sys

from tools.common import ROOT

BEARTYPE_PLUGIN = "tests.beartype_plugin"
TYPE_CHECKED_PACKAGES = "lib,tools,days"
COVERAGE_OPTIONS = ("--cov=lib", "--cov=tools", "--cov-report=term-missing:skip-covered")


def pytest_command(extra: list[str]) -> list[str]:
    """The full pytest command line for the given extra arguments."""
    return [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        BEARTYPE_PLUGIN,
        f"--beartype-packages={TYPE_CHECKED_PACKAGES}",
        *COVERAGE_OPTIONS,
        *extra,
    ]


def main() -> None:
    """CLI entry point: pytest's output goes straight to the terminal, its exit code becomes ours."""
    completed = subprocess.run(pytest_command(sys.argv[1:]), cwd=ROOT, check=False)
    sys.exit(completed.returncode)


if __name__ == "__main__":
    main()
