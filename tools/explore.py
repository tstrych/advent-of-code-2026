"""Run a day's ad-hoc input analysis with capped output.

usage: aoc-explore DAY [FILE]
  imports days.dayNN.explore, calls `explore(text) -> object` on FILE (default input.txt)
  and prints the returned summary, capped so the input never floods the context.
"""

from __future__ import annotations

import importlib
import pprint
import sys

from tools.common import day_dir

MAX_LINES = 40
MAX_CHARS = 4000
RENDER_WIDTH = 110
USAGE = "usage: aoc-explore DAY [FILE]; needs days/dayNN/explore.py defining explore(text) -> object"


def capped(text: str) -> str:
    """At most MAX_LINES lines and MAX_CHARS characters, with a note when cut."""
    lines = text.splitlines()
    shown = "\n".join(lines[:MAX_LINES])[:MAX_CHARS]
    if len(shown) < len(text):
        return f"{shown}\n... cut ({len(lines)} lines, {len(text)} chars): return a smaller summary"
    return shown


def main() -> None:
    """CLI entry point."""
    if len(sys.argv) < 2:
        sys.exit(USAGE)
    day = int(sys.argv[1])
    filename = sys.argv[2] if len(sys.argv) > 2 else "input.txt"
    if not (day_dir(day) / "explore.py").exists():
        sys.exit(USAGE)
    module = importlib.import_module(f"days.day{day:02d}.explore")
    summary = module.explore((day_dir(day) / filename).read_text())
    rendered = summary if isinstance(summary, str) else pprint.pformat(summary, width=RENDER_WIDTH)
    print(capped(rendered))


if __name__ == "__main__":
    main()
