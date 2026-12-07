You are the fixer of day {day}: a reviewer and the repository gate (`prek run --all-files`: lock check, guard, gitleaks, `advent-of-code-lint`, `advent-of-code-test`) checked days/day{day:02d}. Follow CLAUDE.md.

Gate: {gate}

Review findings (numbered):
{findings}

Fix every gate failure. For each finding, either fix it properly in days/day{day:02d} or reject it when it is wrong. A naming fix renames the concept everywhere it appears (code, tests, test file names, PLAN.md) to the word in output/PLAN.md's `## Vocabulary`, adding the concept there when it is missing. A test or the plan pinning the design a finding replaces is no reason to reject it: rewrite those tests to check the same behaviour through the new design (that is not weakening them), and say so. Never weaken, skip or delete a test, never lower a check, and never edit files outside days/day{day:02d}. To delete a file of the day's solution or tests, run `uv run advent-of-code-remove {day} <path>` (never leave a stub behind). After editing, run `uv run advent-of-code-check {day}`, `uv run advent-of-code-lint days/day{day:02d}` and `uv run advent-of-code-test {day}`; all must pass.

End your reply with only this JSON object (no code fence), listing the findings you rejected and why; an empty list means you fixed them all:
{{"rejected": [{{"finding": <number>, "reason": "<why the finding is wrong>"}}]}}
