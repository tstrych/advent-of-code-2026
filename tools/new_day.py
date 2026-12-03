"""Scaffold days/dayNN (input/, solution/, output/) and fetch input + puzzle if an AoC session exists.

usage: aoc-new DAY

  days/dayNN/input/      puzzle.md, input.txt, example*.txt     private, git-ignored
  days/dayNN/solution/   solve.py (+ helper modules)            the published Python package
  days/dayNN/output/     PLAN.md, answers.json, later AGENT_LOG.md, attempts.json, emails/
"""

from __future__ import annotations

import sys

from tools import aoc_api
from tools.common import ROOT, Answers, day_dir, input_dir, output_dir, save_answers, solution_dir

TEMPLATES = ROOT / "tools" / "template"
ANSWER_FILES = ("example1.txt", "input.txt")


def _from_template(name: str, day: int) -> str:
    return (TEMPLATES / name).read_text().replace("DD", f"{day:02d}")


def scaffold(day: int) -> None:
    """Create the day folders and files (idempotent) and fetch what AoC offers."""
    for folder in (input_dir(day), solution_dir(day), output_dir(day)):
        folder.mkdir(parents=True, exist_ok=True)
    planned = {
        day_dir(day) / "__init__.py": "",
        solution_dir(day) / "__init__.py": "",
        solution_dir(day) / "solve.py": _from_template("solve.py", day),
        output_dir(day) / "PLAN.md": _from_template("PLAN.md", day),
        input_dir(day) / "example1.txt": "",
    }
    missing = [path for path in planned if not path.exists()]
    created = [str(path.relative_to(day_dir(day))) for path in missing]
    for path in missing:
        path.write_text(planned[path])
    if not (output_dir(day) / "answers.json").exists():
        empty: Answers = {name: {"p1": None, "p2": None} for name in ANSWER_FILES}
        save_answers(day, empty)
        created.append("output/answers.json")
    print(f"days/day{day:02d}: created {', '.join(created) or 'nothing (exists)'}")

    if aoc_api.find_session() is None:
        print(f"no AoC session configured: save the input to days/day{day:02d}/input/input.txt yourself")
        return
    aoc_api.cmd_input(day)
    if not (input_dir(day) / "puzzle.md").exists():
        aoc_api.cmd_puzzle(day)


def main() -> None:
    """CLI entry point."""
    scaffold(int(sys.argv[1]))


if __name__ == "__main__":
    main()
