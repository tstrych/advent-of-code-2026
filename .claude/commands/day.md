---
description: PLAN part 1 of an AoC day (Opus) — scaffold, fetch, example test, output/PLAN.md. No solution code.
argument-hint: <day number>
model: claude-opus-5-5
allowed-tools: Bash(uv run aoc-new:*), Bash(uv run aoc-check:*), Bash(uv run aoc-peek:*), Bash(uv run aoc-explore:*)
---
Day $ARGUMENTS, part 1 — PLANNING phase. Setup output:
!`uv run aoc-new $ARGUMENTS`
Regression of earlier days:
!`uv run aoc-check --all`

You are the planner. Do NOT write code in `days/dayNN/solution/` except `explore.py`; `/impl` (Sonnet) implements from your plan.
Day layout: `input/` (puzzle.md, input.txt, example*.txt) · `solution/` (solve.py + modules) · `output/` (PLAN.md, answers.json).
1. Read `input/puzzle.md` (or the puzzle I paste). Put the example in `input/example1.txt` (more as `example2.txt`…),
   expected answers in `output/answers.json`.
2. `uv run aoc-peek $ARGUMENTS` the real input; for deeper structure write `solution/explore.py` and run
   `uv run aoc-explore $ARGUMENTS`. Note anything the example doesn't show.
3. Fill the Part 1 section of `output/PLAN.md` so a less capable model can implement it without the puzzle:
   file structure (modules in `solution/` + responsibilities), sizes → target complexity, parse format, types,
   algorithm as numbered steps naming the functions, edge cases. Fixed kinds that carry different data are one
   frozen dataclass per kind joined in a `type` union (never an Enum plus fields some kinds leave meaningless).
   Unless part 1 is a direct formula, plan `brute1` + `gen(rng)` (tiny random inputs): `aoc-check --diff`
   compares them before every submit.
4. Reply with one line: approach + complexity. (Interactive: then run `/impl $ARGUMENTS 1`.)
