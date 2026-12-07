Day {day}: both answers were accepted by Advent of Code, but while the tests were written the test planner confirmed a bug in days/day{day:02d}/solution:

{bug}

Reproduce it on the smallest input and state the root cause in one sentence before changing anything. Then make the smallest fix in days/day{day:02d}/solution that removes it: no new algorithm, no edits to the tests or output/PLAN.md. `uv run advent-of-code-check {day}` must still PASS (the accepted answers are ground truth) and `uv run advent-of-code-lint days/day{day:02d}/solution` must print `quality: clean`. If it cannot be fixed that way, or the fix would change an accepted answer, reply `STUCK: <why>` and change nothing. Reply with the cause and the fix, one line each.
