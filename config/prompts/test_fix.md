`uv run advent-of-code-test {day}` is still red. Missing kinds (no passing test): {missing}. Coverage of days/day{day:02d}/solution: {coverage:.1f}% (floor {floor:.0f}%). Failing tests:
{failures}

Fix the tests in days/day{day:02d}/tests (or add the missing kinds) following the `## Test plan` in output/PLAN.md, name tests and helpers with the words of its `## Vocabulary`, then run `uv run advent-of-code-test {day}` until it exits 0. Never weaken an assertion to make it pass and never edit the solution: if a test exposes a real bug in the solution, or the plan asks for something false, reply `STUCK: <the bug or the false claim, with the smallest input>`.
