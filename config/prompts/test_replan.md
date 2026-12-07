Day {day}: the test writer stopped while implementing your `## Test plan` in days/day{day:02d}/output/PLAN.md and replied:

{stuck}

Decide who is right, with evidence, before changing anything: reproduce the claim on the smallest input (run `uv run advent-of-code-test {day}` and read the failing test, work the counter-example by hand against the definitions in output/PLAN.md and puzzle.md). The answers in output/answers.json were accepted by Advent of Code: they are ground truth.

- The plan is wrong (a false invariant, a wrong expected value, an impossible case): correct only that item in `## Test plan`. Replace a false claim with the strongest true one (bounds, an equality under the condition where it holds, monotonicity), never by deleting it. Reply `REVISED: <what changed and why it holds>`.
- The plan is right and the solution is wrong: reply `{solution_bug}: <the bug and the smallest input showing it>`. The implementer then fixes it, checked against the accepted answers. Never bend the plan to fit a bug.
- The plan is right and the writer misread it: reply `WRITER WRONG: <what the plan means>`.

Edit only output/PLAN.md. Never touch solution/ or the tests.
