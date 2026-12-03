"""Scaffold days/dayNN from tools/template; fetch input + puzzle if an AoC session is configured.

usage: aoc-new DAY
"""

from __future__ import annotations

import json
import sys

from tools import aoc_api
from tools.common import ROOT, day_dir

TEMPLATES = ("solution.py", "PLAN.md")


def scaffold(day: int) -> None:
    """Create the day folder (idempotent) and fetch what AoC offers."""
    folder = day_dir(day)
    folder.mkdir(parents=True, exist_ok=True)
    created = []
    for name in TEMPLATES:
        if not (folder / name).exists():
            template = (ROOT / "tools" / "template" / name).read_text()
            (folder / name).write_text(template.replace("DD", f"{day:02d}"))
            created.append(name)
    for name in ("__init__.py", "example1.txt"):
        if not (folder / name).exists():
            (folder / name).write_text("")
            created.append(name)
    if not (folder / "answers.json").exists():
        answers = {"example1.txt": {"p1": None, "p2": None}, "input.txt": {"p1": None, "p2": None}}
        (folder / "answers.json").write_text(json.dumps(answers, indent=2) + "\n")
        created.append("answers.json")
    print(f"days/day{day:02d}: created {', '.join(created) or 'nothing (exists)'}")

    if aoc_api.find_session() is None:
        print(f"no AoC session configured: paste the puzzle into chat, save input to days/day{day:02d}/input.txt")
        return
    aoc_api.cmd_input(day)
    if not (folder / "puzzle.md").exists():
        aoc_api.cmd_puzzle(day)


def main() -> None:
    """CLI entry point."""
    scaffold(int(sys.argv[1]))


if __name__ == "__main__":
    main()
