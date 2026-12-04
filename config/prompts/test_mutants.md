`uv run aoc-test {day}` is green, but mutation testing shows the tests would not notice the solution being wrong: {caught} of {total} deliberately broken versions of days/day{day:02d}/solution were caught ({score:.0f}%, floor {floor:.0f}%). Surviving mutants (module.x_function__mutmut_N names the function that was changed):
{survivors}

Strengthen the tests in days/day{day:02d}/tests so they pin exact behaviour of those functions: exact expected values on small hand-made cases, boundaries, off-by-one, each branch. Never edit the solution and never weaken an assertion. Then run `uv run aoc-test {day}` (must stay green) and `uv run aoc-mutate {day}` until it exits 0. A mutant that cannot change any result (equivalent) may stay; say which in your reply.
