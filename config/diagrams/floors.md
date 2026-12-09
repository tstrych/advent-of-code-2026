| What | Floor or limit | Enforced by |
|---|---|---|
| a day's solution coverage | ≥ {day_coverage:.0f}% | `advent-of-code-test N` |
| a day's mutants caught | ≥ {day_mutation:.0f}% | `advent-of-code-mutation-test N`, nightly test phase |
| a day's required test kinds | {kind_names} | `advent-of-code-test N`, policy test |
| a day's optional test kinds | each decided in the test plan: {optional_names} | `advent-of-code-test N` |
| whole-repo coverage (config, lib, tools) | ≥ {repo_coverage:.0f}% | `advent-of-code-test` |
| every repo module's coverage | ≥ {module_coverage:.0f}% (exceptions ratchet up) | `advent-of-code-test` |
| surviving mutants in lib/ | ≤ {lib_survivors} | nightly mutation workflow |
| implementation rounds per part | {max_rounds} | `advent-of-code-nightly` |
| planners per round when one replies STUCK | {planner_opinions} | `advent-of-code-nightly` |
| wrong answers per part | {max_submits} | `advent-of-code-nightly` |
| one Claude run | ${budget_usd:.0f}, {claude_timeout_s:.0f} s | `advent-of-code-nightly` |
| review-fix commits on a day PR | {ci_fix_rounds} | `review.yml` |
| test fix rounds / review fix rounds | {fix_rounds} / {review_rounds} | `advent-of-code-nightly` |
| one part on the real input | < {part_timeout_s:.0f} s | `advent-of-code-check` |
| module length / modules per package | {max_module_lines} lines / {max_modules} | `advent-of-code-lint` |
