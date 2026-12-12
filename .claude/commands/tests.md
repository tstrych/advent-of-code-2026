---
description: IMPLEMENT the day's test suite (Sonnet) strictly from the `## Test plan` in output/PLAN.md
argument-hint: <day number>
model: claude-sonnet-5-5
allowed-tools: Bash(uv run advent-of-code-test:*), Bash(uv run advent-of-code-mutation-test:*), Bash(uv run advent-of-code-check:*), Bash(uv run advent-of-code-lint:*)
---
Day $0 — TEST IMPLEMENTATION phase.

1. Read the `## Test plan` section of `days/dayNN/output/PLAN.md` and the modules in `days/dayNN/solution/`.
2. Write `days/dayNN/tests/test_<kind>.py`, one file per kind the plan names, exactly the planned cases; `unit` cases
   go into `days/dayNN/tests/unit/test_<module>.py` (mirroring `solution/`), extending the implementer's file when
   it exists, never a second file for the same module:
   - never write the examples' or the accepted answers' checks: `tests/test_days.py` is their one home and
     `advent-of-code-test N` runs it for this day (acceptance and regression kinds);
   - `test_smoke.py` is one test calling `day_files.example_seconds(...)` (see the plan) and asserting every
     example finished under the budget; no `callable(...)` or constant checks;
   - each file declares its kind once, at module level: `pytestmark = pytest.mark.<kind>` (no other kind marker
     in the file; advent-of-code-test refuses a test with zero or several kinds);
   - import the solution absolutely (`from days.dayNN.solution.solve import parse, part1`);
   - `property` and `fuzz` use hypothesis with `@settings(max_examples=...)` as planned (≤ 50);
   - puzzle files (`input/` is private and git-ignored, so absent on CI) are read ONLY through the `day_files`
     fixture of `days/conftest.py`: `day_files.text("example1.txt")` returns the text or SKIPS the test with the
     reason when the file is missing; `day_files.answers()` gives `output/answers.json` (nulls dropped). Never
     `open()` / `read_text()` a puzzle file yourself and never import `tools` from a day test (days may import
     only `lib`). Only `smoke`, `performance` and rejected-answer `regression` cases read puzzle files; every other kind
     uses literal inputs written in the test. Never print `input.txt`. Annotate the fixture argument as
     `day_files: DayFiles` (`from days.conftest import DayFiles`);
   - `contract` tests (if planned) call the solution's deal-decorated functions and catch
     `deal.PreContractError` / `deal.PostContractError` with `pytest.raises`; add a contract to `solution/` only
     where the plan names it;
   - module constants are fine in tests; no `#` comments, full type hints, docstrings on every test.
3. Run `uv run advent-of-code-test $0` until it prints `day.. tests GREEN`. Then `uv run advent-of-code-lint days/dayNN/tests` must
   print `quality: clean`.
   - A test that fails because the solution is wrong is a real bug, but never edit `solution/` yourself: reply
     `STUCK: <the bug and the smallest input showing it>`. The test planner confirms it and the implementer fixes
     it against the accepted answers; you then continue in this session.
   - Never weaken, skip or delete a planned test to get green. Coverage below 90%: add the cases the plan's
     coverage notes call for, not assertion-free calls.
   - If you cannot get green because the plan asks for something false, reply `STUCK: <why>`: the test planner
     checks the claim and corrects the plan or explains it.
4. Reply with ONLY the `advent-of-code-test` line, the `advent-of-code-lint` line, and any bug fixed in one line.
