| What | Floor or limit | Enforced by |
|---|---|---|
| a day's solution coverage | ≥ {day_coverage:.0f}% | `aoc-test N` |
| a day's mutants caught | ≥ {day_mutation:.0f}% | `aoc-mutate N`, nightly test phase |
| a day's required test kinds | {kind_names} | `aoc-test N`, policy test |
| a day's optional test kinds | each decided in the test plan: {optional_names} | `aoc-test N` |
| whole-repo coverage (config, lib, tools) | ≥ {repo_coverage:.0f}% | `aoc-test` |
| every repo module's coverage | ≥ {module_coverage:.0f}% (exceptions ratchet up) | `aoc-test` |
| surviving mutants in lib/ | ≤ {lib_survivors} | nightly mutation workflow |
| implementation rounds per part | {max_rounds} | `aoc-auto` |
| test fix rounds / review fix rounds | {fix_rounds} / {review_rounds} | `aoc-auto` |
| one part on the real input | < {part_timeout_s:.0f} s | `aoc-check` |
| module length / modules per package | {max_module_lines} lines / {max_modules} | `aoc-lint` |
