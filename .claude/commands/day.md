---
description: PLAN part 1 of an AoC day (Opus) — scaffold, fetch, example test, PLAN.md. No solution code.
argument-hint: <day number>
model: claude-opus-5-5
allowed-tools: Bash(uv run tools/new_day.py:*), Bash(uv run tools/check.py:*)
---
Day $ARGUMENTS, part 1 — PLANNING phase. Setup output:
!`uv run tools/new_day.py $ARGUMENTS`
Regression of earlier days:
!`uv run tools/check.py --all 2>&1 | grep -v PASS || echo "all previous days PASS"`

You are the planner. Do NOT write `solution.py` code; `/impl` (Sonnet) implements from your plan.
1. Read `puzzle.md` (or the puzzle I paste). Put the example in `example1.txt` (more as `example2.txt`…), expected answers in `answers.json`.
2. `uv run tools/peek.py $ARGUMENTS` the real input. Note anything the example doesn't show.
3. Fill the Part 1 section of `days/dayNN/PLAN.md` so a less capable model can implement it without the puzzle:
   sizes → target complexity, parse format, algorithm as numbered steps, data structures, edge cases.
4. Reply with one line: approach + complexity. (Interactive: then run `/impl $ARGUMENTS 1`.)
