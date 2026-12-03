---
description: IMPLEMENT a planned AoC part (Sonnet) strictly from PLAN.md
argument-hint: <day number> <part 1|2>
model: claude-sonnet-5-5
allowed-tools: Bash(uv run tools/check.py:*), Bash(uv run tools/scale.py:*)
---
Implement day/part: $ARGUMENTS — IMPLEMENTATION phase.

1. Read `days/dayNN/PLAN.md` (the part you're implementing) and `solution.py`. Read `puzzle.md` only if
   the plan is unclear on a detail.
2. Implement exactly the planned algorithm in `solution.py` (`parse` + `partN`, using `lib/aoc.py`).
   Don't swap in a different algorithm: if the plan is wrong or too slow, reply `STUCK: <why>`
   and the planner will revise it. Never install packages: if one is required reply
   `NEED PACKAGE: <name>: <why>`.
3. Verify: hooks run the examples on each edit; then `uv run tools/check.py <day>` (plus `--diff`
   and the `scale.py` command if the plan asks). The real input must finish in < 60s.
4. Reply with ONLY: the answer, runtime, one line. Don't submit unless I say so.
