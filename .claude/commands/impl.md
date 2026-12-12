---
description: IMPLEMENT a planned Advent of Code part (Sonnet) strictly from output/PLAN.md
argument-hint: <day number> <part 1|2>
model: claude-sonnet-5-5
allowed-tools: Bash(uv run advent-of-code-check:*), Bash(uv run advent-of-code-measure-scaling:*), Bash(uv run advent-of-code-lint:*), Bash(uv run advent-of-code-test:*)
---
Implement day/part: $ARGUMENTS — IMPLEMENTATION phase.

1. Read `days/dayNN/output/PLAN.md` (the part you're implementing) and `days/dayNN/solution/solve.py`.
   Read `input/puzzle.md` only if the plan is unclear on a detail.
2. Tests first: for every helper module the plan names, write `tests/unit/test_<module>.py`, mirroring the module's path under `solution/` (`days/day06/solution/panel/wiring.py` → `days/day06/tests/unit/panel/test_wiring.py`, `pytestmark = pytest.mark.unit`; pytest, small
   cases from the plan) and see it fail. Then implement exactly the planned algorithm, in the files the plan's
   "File structure" names, all inside
   `days/dayNN/solution/` (absolute imports: `from days.dayNN.solution.model import X`); `solve.py` only
   wires `parse` + `partN`, using `lib/`.
   Name everything with the words of the plan's `## Vocabulary`; a concept it lacks is added there first.
   Don't swap in a different algorithm: if the plan is wrong or too slow, reply `STUCK: <why>`
   and the planner will revise it. Never install packages: if one is required reply
   `NEED PACKAGE: <name>: <why>`.
3. Verify: hooks run the examples on each edit; then `uv run advent-of-code-check <day>` (plus `--diff`
   and the `advent-of-code-measure-scaling` command if the plan asks). The real input must finish in < 60s.
   Then `uv run advent-of-code-lint days/dayNN/solution` must print `quality: clean` (typed, readable, PEP 8:
   follow `tools/template/solve.py`).
4. Reply with ONLY: the answer, runtime, one line. Don't submit unless I say so.
