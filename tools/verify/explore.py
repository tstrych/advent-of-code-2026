"""Run a day's ad-hoc input analysis with capped output.

usage: advent-of-code-explore-input DAY [FILE]
  imports days.dayNN.solution.explore, calls `explore(text) -> object` on FILE (default input.txt)
  and prints the returned summary, capped so the input never floods the context.
"""

from __future__ import annotations

import argparse
import importlib
import pprint

from config.settings import settings
from tools.day_files import input_dir, solution_files
from tools.runner.launch import solution_module


def capped_output(text: str) -> str:
    """At most settings().verify.explore_max_lines lines and explore_max_chars characters, with a note when cut."""
    caps = settings().verify
    lines = text.splitlines()
    shown = "\n".join(lines[: caps.explore_max_lines])[: caps.explore_max_chars]
    if len(shown) < len("\n".join(lines)):
        return f"{shown}\n... cut ({len(lines)} lines, {len(text)} chars): return a smaller summary"
    return shown


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="needs days/dayNN/solution/explore.py defining explore(text) -> object",
    )
    parser.add_argument("day", type=int)
    parser.add_argument("file", nargs="?", default=settings().paths.input_file)
    args = parser.parse_args()
    if not solution_files(args.day).explore.exists():
        parser.error(f"day {args.day} has no solution/explore.py defining explore(text) -> object")
    module = importlib.import_module(solution_module(args.day, "explore"))
    summary = module.explore((input_dir(args.day) / args.file).read_text())
    width = settings().verify.explore_render_width
    rendered = summary if isinstance(summary, str) else pprint.pformat(summary, width=width)
    print(capped_output(rendered))


if __name__ == "__main__":
    main()
