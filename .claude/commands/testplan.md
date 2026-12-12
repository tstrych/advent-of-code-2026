---
description: PLAN the day's test suite (Opus) — appends `## Test plan` to output/PLAN.md. No test code.
argument-hint: <day number>
model: claude-opus-5-5
allowed-tools: Bash(uv run advent-of-code-check:*), Bash(uv run advent-of-code-input-stats:*), Bash(uv run advent-of-code-explore-input:*)
---
Day $0 — TEST PLANNING phase. Current state of the day:
!`uv run advent-of-code-check $0`

You are the test planner. Do NOT write test code or touch `solution/`; `/tests $0` (Sonnet) implements your plan.
1. Read `days/dayNN/output/PLAN.md`, every module in `days/dayNN/solution/` (not `explore.py`), `input/puzzle.md`,
   `output/answers.json` and `output/attempts.json`. Never read `input.txt` (use `advent-of-code-input-stats $0` for its shape).
2. Append a `## Test plan` section to `output/PLAN.md` (keep everything above it unchanged). One subsection per
   kind, each listing concrete cases: the function called, the exact input (literal values or a hypothesis
   strategy with its bounds) and the exact expected result or invariant. Name the file: `tests/test_<kind>.py`; `unit` cases name the module file `tests/unit/test_<module>.py`.
   Only smoke / performance cases may use puzzle files; all others use literal inputs. Test, file and helper names
   use the words of `## Vocabulary`.
   Required kinds (all of them, each with at least one case):
   - `smoke`: one test: every example with an expected answer runs end to end (parse, then each part it answers)
     in under a second, via `day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})`.
     Never `callable(...)` or constant checks: a smoke test must exercise the real path.
   - `unit`: each helper function in isolation, including the edge cases PLAN.md names; small literal inputs. The
     implementer's test-first files already live in `tests/unit/` (mirroring `solution/`): read them and plan only
     the cases they lack, added to the same file; a module without one gets a new `tests/unit/test_<module>.py`.
   - `functional`: `parse` → `part1` / `part2` on hand-made inputs smaller than the examples, expected by hand.
   - `acceptance`: nothing to plan. `tests/test_days.py` checks every example answer in `output/answers.json`
     (and `advent-of-code-test N` counts it for this day); make sure every example the plan relies on has its answers there.
   - `property`: hypothesis invariants (round trips, monotonicity, agreement with a brute force on tiny inputs,
     order independence); give the strategy and `max_examples` (≤ 50).
   - `fuzz`: malformed or random text into `parse`: it raises the documented exception (name it) or returns
     the planned type, never anything else; `max_examples` ≤ 50.
   Optional kinds — decide EVERY one of them with its own heading, `### <kind> — <decision>`. The decision is
   either the test file's path in backticks right after the dash (then at least one test of that kind must pass)
   or why the kind does not apply, in a few words (`### contract — not applicable: no invariant is crisp`).
   `advent-of-code-test N` is red while any of component, regression, performance or contract is undecided.
   - `component`: one module of `solution/` as a whole (several of its functions together) when the design has
     more than one module with real logic; not applicable when solve.py only wires single-purpose helpers.
   - `regression`: accepted real-input answers are already checked by `tests/test_days.py`; plan one case per
     rejected answer in `output/attempts.json` (the solution must not return it), in `tests/test_regression.py`.
   - `performance`: the real input stays under the plan's time target (only if the part is slow-prone).
   - `contract`: [deal](https://github.com/life4/deal) contracts for invariants that are crisp and cheap to
     check (output sorted, counts never negative, a result inside the input's bounds). The plan names the
     function, the decorator (`@deal.pre` / `@deal.post` / `@deal.ensure`) and a named predicate function (no
     lambdas); `/tests` adds them to `solution/` and the test shows each holds on the examples and that a
     violating call raises `deal.PreContractError` / `deal.PostContractError`. Skip it when no invariant is
     crisp; `lib/` helpers (`bfs`, `dijkstra`, `find_cycle`, `merge_intervals`) already carry theirs.
3. Coverage target: every line of the solution package except `explore.py` (advent-of-code-test fails below 90%). Point out
   which cases cover which branch when a branch is only hit by one case.
4. Reply with one line: number of cases per kind.
