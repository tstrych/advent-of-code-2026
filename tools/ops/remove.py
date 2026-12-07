"""Delete files of one day's solution or tests: the only deletion the unattended agents may run.

usage: advent-of-code-remove DAY PATH [PATH ...]
  every PATH must be a file inside days/dayNN/solution or days/dayNN/tests once resolved (no `..` escapes, no
  folders, no other day); if any PATH is refused, nothing is deleted. Prints one `removed <path>` line per file.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from config.settings import project_root, repo_relative
from tools.day_files import day_tests_dir, solution_dir
from tools.runtime import fail


def removable(day: int, path: Path) -> bool:
    """A file inside the day's solution or tests folder."""
    folders = (solution_dir(day).resolve(), day_tests_dir(day).resolve())
    return path.is_file() and any(folder in path.parents for folder in folders)


def refusals(day: int, paths: list[Path]) -> list[str]:
    """One line per path that may not be removed, naming what is allowed."""
    allowed = f"{repo_relative(solution_dir(day))} or {repo_relative(day_tests_dir(day))}"
    return [f"{path}: not a file inside {allowed}" for path in paths if not removable(day, path)]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(prog="advent-of-code-remove", description=__doc__)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("day", type=int)
    parser.add_argument("paths", nargs="+")
    arguments = parser.parse_args()
    day: int = arguments.day
    resolved = [(project_root() / path).resolve() for path in arguments.paths]
    refused = refusals(day, resolved)
    if refused:
        listed = "; ".join(refused)
        fail(f"advent-of-code-remove refused, nothing deleted: {listed}")
    for path in resolved:
        path.unlink()
        print(f"removed {repo_relative(path)}")


if __name__ == "__main__":
    main()
