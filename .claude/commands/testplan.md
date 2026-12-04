---
description: PLAN the day's test suite (Opus) — appends `## Test plan` to output/PLAN.md. No test code.
argument-hint: <day number>
model: claude-opus-5-5
allowed-tools: Bash(uv run aoc-check:*), Bash(uv run aoc-peek:*), Bash(uv run aoc-explore:*)
---
Day $0 — TEST PLANNING phase. Current state of the day:
!`uv run aoc-check $0`

You are the test planner. Do NOT write test code or touch `solution/`; `/tests $0` (Sonnet) implements your plan.
1. Read `days/dayNN/output/PLAN.md`, every module in `days/dayNN/solution/` (not `explore.py`), `input/puzzle.md`,
   `output/answers.json` and `output/attempts.json`. Never read `input.txt` (use `aoc-peek $0` for its shape).
2. Append a `## Test plan` section to `output/PLAN.md` (keep everything above it unchanged). One subsection per
   kind, each listing concrete cases: the function called, the exact input (literal values or a hypothesis
   strategy with its bounds) and the exact expected result or invariant. Name the file: `tests/test_<kind>.py`.
   Only acceptance / regression / performance cases may use puzzle files; all others use literal inputs.
   Required kinds (all of them, each with at least one case):
   - `smoke`: the solution package imports; `parse` of the smallest example returns the planned type.
   - `unit`: each helper function in isolation, including the edge cases PLAN.md names; small literal inputs.
   - `functional`: `parse` → `part1` / `part2` on hand-made inputs smaller than the examples, expected by hand.
   - `acceptance`: every example in `output/answers.json` through `parse` + `partN`, read with the `day_files`
     fixture (`day_files.text(name)`, `day_files.answers()`; it skips when the private file is absent, as on CI).
     Never copy expected answers into the test.
   - `property`: hypothesis invariants (round trips, monotonicity, agreement with a brute force on tiny inputs,
     order independence); give the strategy and `max_examples` (≤ 50).
   - `fuzz`: malformed or random text into `parse`: it raises the documented exception (name it) or returns
     the planned type, never anything else; `max_examples` ≤ 50.
   Optional, when they apply:
   - `regression`: one case per rejected answer in `output/attempts.json` (the solution must not return it)
     and one per accepted real-input answer, read via `day_files.answers()` / `day_files.text("input.txt")`.
   - `performance`: the real input stays under the plan's time target (only if the part is slow-prone).
   - `contract`: [deal](https://github.com/life4/deal) contracts for invariants that are crisp and cheap to
     check (output sorted, counts never negative, a result inside the input's bounds). The plan names the
     function, the decorator (`@deal.pre` / `@deal.post` / `@deal.ensure`) and a named predicate function (no
     lambdas); `/tests` adds them to `solution/` and the test shows each holds on the examples and that a
     violating call raises `deal.PreContractError` / `deal.PostContractError`. Skip it when no invariant is
     crisp; `lib/` helpers (`bfs`, `dijkstra`, `find_cycle`, `merge_intervals`) already carry theirs.
3. Coverage target: every line of the solution package except `explore.py` (aoc-test fails below 90%). Point out
   which cases cover which branch when a branch is only hit by one case.
4. Reply with one line: number of cases per kind.
