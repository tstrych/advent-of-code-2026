---
description: PLAN part 2 of an AoC day (Opus) — complexity-first. No solution code.
argument-hint: <day number> [extra hints, e.g. "too high: 123"]
model: claude-opus-5-5
allowed-tools: Bash(uv run tools/aoc_api.py puzzle:*), Bash(uv run tools/check.py:*)
---
Part 2 for day $ARGUMENTS — PLANNING phase.
!`uv run tools/aoc_api.py puzzle $(echo $ARGUMENTS | cut -d' ' -f1) 2>&1 | tail -1`

You are the planner. Do NOT write `solution.py` code; `/impl` (Sonnet) implements from your plan.
Read ONLY the part 2 section of `puzzle.md` (or what I paste). Then, per CLAUDE.md:
1. Add the part 2 example answer to `answers.json`.
2. Fill the Part 2 section of `PLAN.md`: what scaled, naive cost, escape route, target ops (< 60s hard limit).
   If naive > 1e8 ops, the plan must NOT be the naive version.
3. Spell the algorithm out as numbered steps, plus: whether `brute2` + `gen` are needed for a `--diff`
   check, and the exact `uv run tools/scale.py ...` command to run if part 2 has a size/steps parameter.
4. Reply with one line: key insight + complexity. (Interactive: then run `/impl <day> 2`.)
