---
description: PLAN part 1 of an Advent of Code day (Opus) — scaffold, fetch, example test, output/PLAN.md. No solution code.
argument-hint: <day number>
model: claude-opus-5-5
allowed-tools: Bash(uv run advent-of-code-new-day:*), Bash(uv run advent-of-code-check:*), Bash(uv run advent-of-code-input-stats:*), Bash(uv run advent-of-code-explore-input:*)
---
Day $ARGUMENTS, part 1 — PLANNING phase. Setup output:
!`uv run advent-of-code-new-day $ARGUMENTS`
Regression of earlier days:
!`uv run advent-of-code-check --all`

You are the planner. Do NOT write code in `days/dayNN/solution/` except `explore.py`; `/impl` (Sonnet) implements from your plan.
Day layout: `input/` (puzzle.md, input.txt, example*.txt) · `solution/` (solve.py + modules) · `output/` (PLAN.md, answers.json).
1. Read `input/puzzle.md` (or the puzzle I paste). Put the example in `input/example1.txt` (more as `example2.txt`…),
   expected answers in `output/answers.json`.
2. `uv run advent-of-code-input-stats $ARGUMENTS` the real input; for deeper structure write `solution/explore.py` and run
   `uv run advent-of-code-explore-input $ARGUMENTS`. Note anything the example doesn't show.
3. First fill `## Vocabulary` in `output/PLAN.md`: one line per puzzle concept, `- `word`: meaning`, one word per
   concept and no word with two meanings (CLAUDE.md). Every type, function and local the plan names uses those words.
   Then fill the Part 1 section so a less capable model can implement it without the puzzle:
   file structure (modules in `solution/` + responsibilities), sizes → target complexity, parse format, types,
   algorithm as numbered steps naming the functions, edge cases. Fixed kinds that carry different data are one
   `Record` (`lib.records`) per kind joined in a `type` union (never an Enum plus fields some kinds leave meaningless).
   Unless part 1 is a direct formula, plan `brute1` + `gen(rng)` (tiny random inputs): `advent-of-code-check --diff`
   compares them before every submit.
   Before you reply STUCK: list the question's readings, the most literal first (a name in the question is usually a
   name in the input); when your method cannot compute a reading, change the method (CLAUDE.md escape routes, e.g. solve
   all constraints at once as one system) before dropping the reading; test each reading with
   `advent-of-code-explore-input`. A part without an example answer is no reason to stop: `bruteN` + `gen` and
   consistency checks on the real input verify it. A STUCK names every reading and method ruled out, with evidence.
4. Reply with one line: approach + complexity. (Interactive: then run `/impl $ARGUMENTS 1`.)
