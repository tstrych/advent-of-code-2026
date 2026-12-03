---
description: IMPLEMENT a planned AoC part (Sonnet) strictly from PLAN.md
argument-hint: <day number> <part 1|2>
model: claude-sonnet-5-5
allowed-tools: Bash(uv run aoc-check:*), Bash(uv run aoc-scale:*), Bash(uv run aoc-lint:*)
---
Implement day/part: $ARGUMENTS — IMPLEMENTATION phase.

1. Read `days/dayNN/PLAN.md` (the part you're implementing) and `solution.py`. Read `puzzle.md` only if
   the plan is unclear on a detail.
2. Implement exactly the planned algorithm, in the files the plan's "File structure" names: helper modules
   inside `days/dayNN/` (absolute imports: `from days.dayNN.model import X`), `solution.py` only wiring `parse` + `partN`, using `lib/aoc.py`.
   Don't swap in a different algorithm: if the plan is wrong or too slow, reply `STUCK: <why>`
   and the planner will revise it. Never install packages: if one is required reply
   `NEED PACKAGE: <name>: <why>`.
3. Verify: hooks run the examples on each edit; then `uv run aoc-check <day>` (plus `--diff`
   and the `aoc-scale` command if the plan asks). The real input must finish in < 60s.
   Then `uv run aoc-lint days/dayNN` must print `quality: clean` (typed, readable, PEP 8: follow
   `tools/template/solution.py`).
4. Reply with ONLY: the answer, runtime, one line. Don't submit unless I say so.
