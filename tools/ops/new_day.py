"""Scaffold days/dayNN (input/, solution/, output/) and fetch input + puzzle if an Advent of Code session exists.

usage: advent-of-code-new-day DAY

  days/dayNN/input/      puzzle.md, input.txt, example*.txt     private, git-ignored
  days/dayNN/solution/   solve.py (+ helper modules)            the published Python package
  days/dayNN/output/     PLAN.md, answers.json, later AGENT_LOG.md, attempts.json, emails/, tests.json
  days/dayNN/tests/      the day's pytest suite (test_<kind>.py), written after the solution
"""

from __future__ import annotations

import argparse
import json

from config.settings import project_root, settings
from tools.answers import Part
from tools.day_files import (
    day_dir,
    day_tests_dir,
    input_dir,
    input_files,
    output_dir,
    output_files,
    solution_dir,
    solution_files,
)
from tools.website import api, cookie


def _from_template(name: str, day: int) -> str:
    templates = project_root() / settings().paths.templates
    return (templates / name).read_text().replace("DD", f"{day:02d}")


def _write_answers_skeleton(day: int) -> None:
    """answers.json with a JSON null (no expectation yet) for each part of each answer file."""
    no_answers = dict.fromkeys(part.key for part in Part)
    skeleton = dict.fromkeys(settings().paths.answer_files, no_answers)
    serialized = json.dumps(skeleton, indent=2)
    output_dir(day).mkdir(parents=True, exist_ok=True)
    output_files(day).answers.write_text(f"{serialized}\n")


def create_files(day: int) -> list[str]:
    """Create the day folders and starter files that are missing (idempotent); their day-relative paths."""
    for folder in (input_dir(day), solution_dir(day), output_dir(day), day_tests_dir(day)):
        folder.mkdir(parents=True, exist_ok=True)
    planned = {
        day_dir(day) / "__init__.py": f'"""Day {day:02d}: input, solution, output and tests."""\n',
        solution_dir(day) / "__init__.py": f'"""Day {day:02d} solution: parse, part1, part2."""\n',
        solution_files(day).solve: _from_template(settings().paths.solve_file, day),
        day_tests_dir(day) / "__init__.py": f'"""Day {day:02d} tests: one module per test kind."""\n',
        output_files(day).plan: _from_template(settings().paths.plan_file, day),
        input_dir(day) / "example1.txt": "",
    }
    missing = [path for path in planned if not path.exists()]
    created = [str(path.relative_to(day_dir(day))) for path in missing]
    for path in missing:
        path.write_text(planned[path])
    if not output_files(day).answers.exists():
        _write_answers_skeleton(day)
        created.append(str(output_files(day).answers.relative_to(day_dir(day))))
    return created


def scaffold(day: int) -> None:
    """Create the day folders and files (idempotent) and fetch what Advent of Code offers."""
    created = create_files(day)
    print(f"days/day{day:02d}: created {', '.join(created) or 'nothing (exists)'}")

    try:
        cookie.find_session()
    except cookie.NoSessionError:
        print(f"no Advent of Code session configured: save the input to {input_files(day).real_input} yourself")
        return
    api.fetch_input(day)
    if not input_files(day).puzzle.exists():
        api.fetch_puzzle(day)


def main() -> None:
    """CLI entry point: advent-of-code-new-day DAY."""
    parser = argparse.ArgumentParser(description="Scaffold a day folder and fetch its input.")
    parser.add_argument("day", type=int)
    scaffold(parser.parse_args().day)


if __name__ == "__main__":
    main()
