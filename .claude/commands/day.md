---
description: PLAN part 1 of an AoC day (Opus) — scaffold, fetch, example test, PLAN.md. No solution code.
argument-hint: <day number>
model: claude-opus-5-5
allowed-tools: Bash(uv run aoc-new:*), Bash(uv run aoc-check:*), Bash(uv run aoc-peek:*), Bash(uv run aoc-explore:*)
---
Day $ARGUMENTS, part 1 — PLANNING phase. Setup output:
!`uv run aoc-new $ARGUMENTS`
Regression of earlier days:
!`uv run aoc-check --all`

You are the planner. Do NOT write `solution.py` code; `/impl` (Sonnet) implements from your plan.
1. Read `puzzle.md` (or the puzzle I paste). Put the example in `example1.txt` (more as `example2.txt`…), expected answers in `answers.json`.
2. `uv run aoc-peek $ARGUMENTS` the real input; for deeper structure write `explore.py` and run
   `uv run aoc-explore $ARGUMENTS`. Note anything the example doesn't show.
3. Fill the Part 1 section of `days/dayNN/PLAN.md` so a less capable model can implement it without the puzzle:
   file structure (modules + responsibilities), sizes → target complexity, parse format, types,
   algorithm as numbered steps naming the functions, edge cases.
4. Reply with one line: approach + complexity. (Interactive: then run `/impl $ARGUMENTS 1`.)
