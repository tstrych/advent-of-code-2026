---
description: PLAN part 2 of an Advent of Code day (Opus) — complexity-first. No solution code.
argument-hint: "<day number> [extra hints, e.g. too high 123]"
model: claude-opus-5-5
allowed-tools: Bash(uv run advent-of-code-site puzzle:*), Bash(uv run advent-of-code-check:*), Bash(uv run advent-of-code-input-stats:*), Bash(uv run advent-of-code-explore-input:*)
---
Part 2 for day $ARGUMENTS — PLANNING phase.
!`uv run advent-of-code-site puzzle $0`

You are the planner. Do NOT write code in `days/dayNN/solution/` except `explore.py`; `/impl` (Sonnet) implements from your plan.
Read ONLY the part 2 section of `input/puzzle.md` (or what I paste). Then, per CLAUDE.md:
1. Add the part 2 example answer to `output/answers.json`.
2. Extend `## Vocabulary` in `output/PLAN.md` with part 2's new concepts: reuse part 1's words, never coin a synonym
   or give a listed word a second meaning (CLAUDE.md). Then fill the Part 2 section: what scaled, naive cost, escape route, target ops (< 60s hard limit).
   If naive > 1e8 ops, the plan must NOT be the naive version.
3. Spell the algorithm out as numbered steps, plus `brute2` + `gen` for the `--diff` check that runs before
   every submit (skip them only when part 2 is a direct formula), and the exact `uv run advent-of-code-measure-scaling ...` command to run if part 2 has a size/steps parameter.
   Before you reply STUCK: list the question's readings, the most literal first (a name in the question is usually a
   name in the input); when your method cannot compute a reading, change the method (CLAUDE.md escape routes, e.g. solve
   all constraints at once as one system) before dropping the reading; test each reading with
   `advent-of-code-explore-input`. A part without an example answer is no reason to stop: `bruteN` + `gen` and
   consistency checks on the real input verify it. A STUCK names every reading and method ruled out, with evidence.
4. Reply with one line: key insight + complexity. (Interactive: then run `/impl <day> 2`.)
