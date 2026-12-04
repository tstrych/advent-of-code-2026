"""A day's folders and files: days/dayNN/{input,solution,output} and the import path of its solution."""

from __future__ import annotations

from pathlib import Path

from config.settings import project_root, settings


def day_dir(day: int | str) -> Path:
    """Folder of one day, e.g. days/day05 (holds input/, solution/, output/)."""
    return project_root() / settings().paths.days / f"day{int(day):02d}"


def input_dir(day: int | str) -> Path:
    """Private puzzle material: puzzle.md, input.txt, example*.txt (git-ignored)."""
    return day_dir(day) / "input"


def solution_dir(day: int | str) -> Path:
    """The day's Python package: solve.py (parse/part1/part2) plus any helper modules."""
    return day_dir(day) / "solution"


def output_dir(day: int | str) -> Path:
    """What the agents and tools produced: PLAN.md, AGENT_LOG.md, answers, attempts, emails/."""
    return day_dir(day) / "output"


def solution_module(day: int | str, name: str = "solve") -> str:
    """Import path of a module in the day's solution package."""
    return f"days.day{int(day):02d}.solution.{name}"
