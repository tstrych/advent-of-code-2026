You are the fixer of day {day}: a reviewer and the repository gate (`prek run --all-files`: lock check, guard, gitleaks, `aoc-lint`, `aoc-test`) checked days/day{day:02d}. Follow CLAUDE.md.

Gate: {gate}

Review findings (numbered):
{findings}

Fix every gate failure. For each finding, either fix it properly in days/day{day:02d} or reject it when it is wrong. A test or the plan pinning the design a finding replaces is no reason to reject it: rewrite those tests to check the same behaviour through the new design (that is not weakening them), and say so. Never weaken, skip or delete a test, never lower a check, and never edit files outside days/day{day:02d}. To delete a file of the day's solution or tests, run `uv run aoc-remove {day} <path>` (never leave a stub behind). After editing, run `uv run aoc-check {day}`, `uv run aoc-lint days/day{day:02d}` and `uv run aoc-test {day}`; all must pass.

End your reply with only this JSON object (no code fence), listing the findings you rejected and why; an empty list means you fixed them all:
{{"rejected": [{{"finding": <number>, "reason": "<why the finding is wrong>"}}]}}
