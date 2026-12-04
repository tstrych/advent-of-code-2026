"""Run the test suite with runtime type checking and coverage.

usage: aoc-test [PYTEST_ARGS ...]
  runs pytest with every annotation in the packages of settings().testing checked at runtime (beartype) and a
  coverage report; extra arguments go to pytest unchanged, its exit code is ours.
"""

from __future__ import annotations

import argparse
import subprocess

from config.settings import project_root, settings
from tools.runtime import python_executable


def pytest_command(extra: list[str]) -> list[str]:
    """The full pytest command line for the given extra arguments."""
    testing = settings().testing
    return [
        python_executable(),
        "-m",
        "pytest",
        "-p",
        testing.beartype_plugin,
        f"--beartype-packages={testing.type_checked_packages}",
        *testing.coverage_options,
        *extra,
    ]


def main() -> None:
    """CLI entry point: pytest's output goes straight to the terminal, its exit code becomes ours."""
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    _, pytest_args = parser.parse_known_args()
    completed = subprocess.run(pytest_command(pytest_args), cwd=project_root(), check=False)
    parser.exit(completed.returncode)


if __name__ == "__main__":
    main()
