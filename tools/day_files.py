"""A day's folders and files: days/dayNN/{input,solution,output,tests}, and which days exist.

Every folder and file name comes from settings().paths; nothing else in tools/ spells them out.
"""

from __future__ import annotations

from pathlib import Path

from config.settings import project_root, settings
from lib.records import Record


class InputFiles(Record):
    """Private puzzle material of a day (git-ignored)."""

    puzzle: Path
    real_input: Path


class SolutionFiles(Record):
    """The modules of a day's solution package the tools look for."""

    solve: Path
    explore: Path


class OutputFiles(Record):
    """What the agents and tools write for a day."""

    answers: Path
    attempts: Path
    plan: Path
    agent_log: Path
    tests_summary: Path
    emails: Path


def day_dir(day: int) -> Path:
    """Folder of one day, e.g. days/day05 (holds input/, solution/, output/, tests/)."""
    return project_root() / settings().paths.days / f"day{day:02d}"


def existing_days() -> list[int]:
    """Every day that has a days/dayNN folder, in order."""
    days_root = project_root() / settings().paths.days
    return sorted(int(folder.name.removeprefix("day")) for folder in days_root.glob("day[0-9][0-9]"))


def input_dir(day: int) -> Path:
    """Private puzzle material: puzzle.md, input.txt, example*.txt (git-ignored)."""
    return day_dir(day) / settings().paths.input_folder


def solution_dir(day: int) -> Path:
    """The day's Python package: solve.py (parse/part1/part2) plus any helper modules."""
    return day_dir(day) / settings().paths.solution_folder


def output_dir(day: int) -> Path:
    """What the agents and tools produced: PLAN.md, AGENT_LOG.md, answers, attempts, emails/."""
    return day_dir(day) / settings().paths.output_folder


def day_tests_dir(day: int) -> Path:
    """days/dayNN/tests/: the day's pytest suite, one module per test kind."""
    return day_dir(day) / settings().paths.day_tests


def input_files(day: int) -> InputFiles:
    """input/puzzle.md and input/input.txt."""
    paths = settings().paths
    return InputFiles(
        puzzle=input_dir(day) / paths.puzzle_file,
        real_input=input_dir(day) / paths.input_file,
    )


def solution_files(day: int) -> SolutionFiles:
    """solution/solve.py and solution/explore.py."""
    paths = settings().paths
    return SolutionFiles(
        solve=solution_dir(day) / paths.solve_file,
        explore=solution_dir(day) / paths.explore_file,
    )


def output_files(day: int) -> OutputFiles:
    """Every file and folder under output/."""
    paths = settings().paths
    folder = output_dir(day)
    return OutputFiles(
        answers=folder / paths.answers_file,
        attempts=folder / paths.attempts_file,
        plan=folder / paths.plan_file,
        agent_log=folder / paths.agent_log_file,
        tests_summary=folder / paths.tests_summary,
        emails=folder / paths.emails_dir,
    )
