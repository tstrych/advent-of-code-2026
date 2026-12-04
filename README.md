# Advent of Code 2026: vibe-coded, verified cheaply

One folder per day (`days/dayNN/` with `input/` (private), `solution/` (code), `output/` (plan, agent log,
answers, attempts, archived e-mails)), one shared system: `CLAUDE.md` (the plan + complexity rules),
`tools/` (verification), `.claude/` (hooks + slash commands).

Python: uv project pinned to 3.15 (`uv sync` once; everything runs via `uv run`).
Models: **Opus 5.5 plans, Sonnet 5.5 implements**. `PLAN.md` is the hand-off, so Sonnet starts with a small context.

## Interactive use
```
claude            # in this folder
/day 4            # Opus: scaffold, fetch, example test, PLAN.md (part 1)
/impl 4 1         # Sonnet: implement part 1 from the plan
/part2 4          # Opus: complexity-first plan for part 2
/impl 4 2         # Sonnet: implement part 2
```

## How this repo resists decay

Code written by agents every night degrades a codebase quickly unless something pushes back automatically.
Everything below runs either on every edit / before Claude may finish (hooks), in `uv run aoc-lint` (whole
repo when run without paths), in `uv run aoc-test`, or before every publish. One line each: what it prevents.

**Quality gate (`aoc-lint`)**
| Tool | Impact over time |
|---|---|
| [ruff](https://github.com/astral-sh/ruff) format + check | Style never drifts and common bugs, insecure patterns (bandit rules) and functions over complexity 10 never land. |
| ruff `A` (flake8-builtins) | Names like `list`, `id`, `input` or a module called `json` can't shadow builtins and the stdlib, so behaviour never silently changes under a name. |
| ruff `PLR0911/0912/0913/0915` | Functions stay small (≤ 20 statements, ≤ 8 branches, ≤ 5 arguments, ≤ 5 returns), so they stay readable and testable. |
| [mypy](https://github.com/python/mypy) `--strict` | Every signature stays typed, so refactors break loudly at check time instead of silently at runtime. |
| [wemake-python-styleguide](https://github.com/wemake-services/wemake-python-styleguide) | Caps names, line density, locals, methods and module size, which is what forces a file that does too much to be split; magic numbers, repeated literals and mutable "constants" must become named, immutable constants. |
| pylint too-many-lines (≤ 200) | Long modules are split before they become the file everyone is afraid to touch. |
| package size (≤ 8 modules) | A package that grows too wide is split into subpackages, so the folder tree keeps showing the design. |
| no-comments rule | Code has to explain itself through names and types, and `noqa` / `type: ignore` escape hatches are impossible. |
| [vulture](https://github.com/jendrikseipp/vulture) + [pyscn](https://github.com/ludo-technologies/pyscn) dead code | Unused and unreachable code is removed instead of accumulating. |
| [pyscn](https://github.com/ludo-technologies/pyscn) clones | Copy-pasted logic is caught while it is still cheap to merge. |
| [typos](https://github.com/crate-ci/typos) | Misspelled names don't spread through the codebase by autocomplete. |
| [tach](https://github.com/tach-org/tach) (`tach.toml`) + pyscn cycles | The declared layering (`day_files ← aoc ← ops ← publishing ← pipeline`, `day_files ← lint ← pipeline`, `verify`, `lib ← days`) cannot erode one convenient import at a time. |
| [deptry](https://github.com/osprey-oss/deptry) | No code can import a package that isn't declared and locked. |
| ruff `TID251` banned APIs | `sys` lives only in `tools/runtime.py` and `re` only in `lib/parsing.py` and the guard, so process plumbing and regexes can't spread. |
| ruff `TID251` + [whenever](https://github.com/ariebovenberg/whenever) | stdlib `datetime` and wall-clock `time.time`/`strftime`/`localtime`/`gmtime` are banned everywhere (no adapter needed); moments are `Instant`s, AoC time is a fixed UTC offset in `tools/clock.py`, and stored timestamps without an offset fail loudly, so a naive or wrong-zone time can't be written or read. |
| `const` stage (CONST001) | Module-level constants exist only in `config/` (pydantic settings) or a day's `solution/constants.py`, so every tunable has one typed home. |
| `none` stage (NONE001) | No `X \| None` types or `= None` defaults outside an explicit allowlist, so optional values are designed, not defaulted. |
| `name` / `same` stages (NAME001, NAME002) | No `utils`/`common`-style modules and no name meaning two things, so the vocabulary stays one word per concept (see "Naming"). |

**Tests (`aoc-test`)**
| Tool | Impact over time |
|---|---|
| [pytest](https://github.com/pytest-dev/pytest) + `tests/test_days.py` | Every solved day stays solved: each accepted answer is a regression test. |
| [hypothesis](https://github.com/HypothesisWorks/hypothesis) | Shared helpers in `lib/` are checked against invariants, not just a few hand-picked cases. |
| [beartype](https://github.com/beartype/beartype) | Type hints are verified at runtime during tests, so annotations can't silently lie. |
| [pytest-randomly](https://github.com/pytest-dev/pytest-randomly) | Random test order exposes hidden shared state before it becomes a flaky bug. |
| [pytest-cov](https://github.com/pytest-dev/pytest-cov) | Coverage floors (repo ≥ 50 %, each day's solution ≥ 90 %) make untested code fail the run, not just show up in a report. |
| `kind_report` plugin | Every test declares exactly one kind marker or the run stops; results are reported per kind. |
| [time-machine](https://github.com/adamchainz/time-machine) | Tests freeze the wall clock (`Instant.now()`) instead of monkeypatching modules, and code that depends on "now" takes it as a parameter, so time-dependent logic is tested at exact moments. |
| [pytest-timeout](https://github.com/pytest-dev/pytest-timeout) | A hung test fails after 60 s instead of stalling the gate or the nightly run. |
| `required_plugins` (pyproject.toml) | A missing pytest plugin (coverage, timeout, benchmark, hypothesis, time-machine) stops the run instead of silently dropping its checks. |
| [deal](https://github.com/life4/deal) contracts | `bfs`, `dijkstra`, `find_cycle` and `merge_intervals` check their postconditions on every call, so a broken invariant fails where it happens. |
| [CrossHair](https://github.com/pschanely/CrossHair) (`tests/lib/test_formal.py`) | Symbolic search for inputs that break a contract, about 5 s per run (bounded, not a proof). |
| [pytest-benchmark](https://github.com/ionelmc/pytest-benchmark) | `lib/` helpers have timings (`uv run aoc-test tests/lib/test_benchmarks.py --benchmark-enable --benchmark-only --no-cov`); off in the normal run. |
| [mutmut](https://github.com/boxed/mutmut) (`uv run mutmut run`, nightly `mutation` workflow) | Finds tests that pass no matter what the code does: 206 mutants of `lib/`, 93 % caught (14 survivors), about 40 s. |
| gate canaries (`tests/lint/test_gate_canaries.py`) | Every `aoc-lint` stage and every TID251 ban must report a planted violation, so a tool that silently stops working fails the tests instead of looking clean. |
| wiring checks (`tests/lint/test_dev_dependencies.py`, `test_gate_paths.py`) | Every dev dependency is run by something or is a documented manual tool, and every tracked Python file is inside the gate's paths. |

## Naming

Names are checked at three levels, from cheapest to broadest:
- **Gate** (`aoc-lint`, every commit, hook and PR): wemake WPS110 refuses vague variable, argument, attribute and
  function names (`data`, `result`, `info`, `tmp`, `val`, `obj`, `item`, `handle`, plus `helper`, `manager`,
  `process`, `util`, `misc`, `stuff`, `thing` from `.flake8`); NAME001 refuses modules and packages called `utils`,
  `helpers`, `misc`, `common`, `stuff`, `base`, `core` or `shared`; NAME002 refuses one public function or class
  name defined in two modules (each `days/dayNN` is its own namespace; `main`, `parse`, `partN`, `test_*` are
  shared on purpose). Lists and allowlists live in `settings().lint`.
- **Review** (`config/prompts/review.md` in the nightly loop, `AI review` on every PR): a naming checklist for what
  no tool sees: names that say how instead of what, abbreviations, one concept under several words, one word for
  two things.
- **Monthly audit** (`.github/workflows/audit.yml`): Sonnet reviews naming and design across the whole repo and
  opens one `audit/<date>` pull request with the renames, which goes through gate and review and is merged by a
  human.

## Testing strategy

Every kind from the classic "pre-production" testing list was considered for two targets: each day's solution
(`days/dayNN/tests/`) and the repository's own code (`tests/<kind>/`). Kinds that don't fit are marked n/a with
the reason, rather than filled with empty tests. Every test declares exactly one kind with a pytest marker (the
`kind_report` plugin refuses any other test), so results are reported per kind. Repo tests are grouped by subject
(`tests/lib`, `tests/tools`, `tests/pipeline`, `tests/cli`); each day's are in `days/dayNN/tests/test_<kind>.py`.
A day's acceptance (examples) and regression (accepted answers) tests are not written per day: `tests/test_days.py`
is their one implementation, parametrised per day, and `aoc-test N` runs it with `--answers-day N`, so they count
towards day N's kinds and coverage. A policy test (`tests/test_day_suites.py`) runs the suite of every day whose
`solve.py` is no longer the scaffold, exactly as `aoc-test N` judges it, and fails on any red reason (a failing
test, a missing required kind: smoke, unit, functional, acceptance, property, fuzz; coverage under 90 %). Where the
private puzzle files are absent (CI) the tests that need them skip and a kind whose tests all skipped still counts;
the committed `tests.json` is never trusted. Status: ✅ in place · 🔜 not yet.

| Kind | Per day | Repo | Why | Status |
|---|---|---|---|---|
| Unit | each helper function in `solution/` | each function in `lib/` and `tools/` | the cheapest place to pin down behaviour and catch a bug | ✅ |
| Component | one module as a whole (e.g. the parser on the example text) | one package (e.g. attempts + answers file round-trip) | catches mistakes in how functions fit together inside a module | ✅ repo · days when the plan names one |
| Functional | `part1`/`part2` on hand-made cases from the plan | each CLI command's behaviour (`aoc-check`, `aoc-scale`, …) | checks what the code does, not how, so refactors stay safe | ✅ |
| Acceptance | the puzzle's own examples with their expected answers (`tests/test_days.py`, per day) | end-to-end on a toy day: scaffold, solve, check, report | the puzzle statement is the customer's spec | ✅ days · ✅ repo (toy days) |
| Regression | the AoC-accepted answer, and never again an answer AoC rejected (`attempts.json`) | a test for every bug fixed so far | a fixed bug or a solved day can never silently break again | ✅ accepted answers (`tests/test_days.py`), 3 bug tests |
| Smoke | every example runs end to end (`parse` then each answered part) in under a second; correctness is acceptance's job | every `aoc-*` command starts (`--help`) | the fastest signal that something fundamental broke | ✅ |
| Property-based | [hypothesis](https://github.com/HypothesisWorks/hypothesis) invariants from the plan | `lib/` invariants (intervals, cycles, BFS, Dijkstra) | hundreds of generated cases find edge cases nobody thought of | ✅ |
| Fuzz | random input text: `parse` returns or raises its documented error, never crashes | random HTML, JSON and hook events into the parsers | malformed input fails loudly and predictably, never strangely | ✅ |
| Contract | [deal](https://github.com/life4/deal) `@pre`/`@post` on solution functions where an invariant is crisp (optional kind in `/testplan`) | postconditions on `bfs`, `dijkstra`, `find_cycle`, `merge_intervals` (`tests/lib/test_contracts.py`) | assumptions are written into the code and checked on every call in tests | ✅ repo · days when the plan names one |
| Formal verification | [CrossHair](https://github.com/pschanely/CrossHair) tries to prove the contracts (bounded) | `crosshair check` on the `lib/` contracts in `tests/lib/test_formal.py` (~5 s) | finds counterexamples to a contract by symbolic search, not sampling | ✅ repo: `bfs`, `find_cycle`; `dijkstra`, `merge_intervals` are a strict xfail (CrossHair crashes on PEP 695 type aliases) · 🔜 days |
| Performance | the real input within the 60 s budget | the gate and the checks stay fast | slow algorithms are rejected by measurement | ✅ days (`aoc-check`, `aoc-scale`) · ✅ repo (`tests/cli/test_repo_speed.py`: `aoc-check 1` and `aoc-lint lib` within budgets from settings) |
| Benchmark | [pytest-benchmark](https://github.com/ionelmc/pytest-benchmark) timings, kept per day | timings for `lib/` helpers (`tests/lib/test_benchmarks.py`, off unless `--benchmark-enable --benchmark-only`) | speed changes become visible as numbers over time | ✅ repo · 🔜 days |
| Coverage | ≥ 90 % of the day's `solution/` | ≥ 85 % of `lib/` and `tools/` | shows what no test exercises, so gaps are visible | ✅ floors enforced (repo 71 % now) |
| Mutation | [mutmut](https://github.com/boxed/mutmut) score on `solution/`, reported (takes minutes) | `lib/`: `uv run mutmut run` / `mutmut results`, nightly `mutation` workflow (93 % caught) | finds tests that would pass no matter what the code does | ✅ repo · 🔜 days |
| Static analysis / lint | `aoc-lint` | `aoc-lint` (whole repo) | see "How this repo resists decay" | ✅ |
| Runtime type checks | [beartype](https://github.com/beartype/beartype) during every test run | same | annotations are verified at runtime, so they can't silently lie | ✅ |
| Random test order | [pytest-randomly](https://github.com/pytest-dev/pytest-randomly) | same | hidden shared state between tests surfaces before it becomes flaky | ✅ |
| Penetration | n/a: solutions have no untrusted input or network surface | tries to sneak secrets, home paths, puzzle files and re-wrapped puzzle quotes past `aoc-guard`, feeds malicious hook events, checks the agents' fences | the publishing safety net is attacked on purpose, not just trusted | ✅ guard rules · ✅ puzzle quotes · ✅ agent limits · ✅ hook-event fuzz |
| Threat modeling | n/a | [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md): cookie, SMTP credentials, OAuth token, puzzle text, prompt injection, supply chain, cost, AoC traffic, each mapped to its test | risks are written down and every one has a mitigation and a test (known gaps listed there) | ✅ |
| Usability, UI/UX | n/a: no UI | every `aoc-*` command: `--help` (smoke) and bad arguments print usage naming the problem and exit non-zero (`tests/cli/test_cli_usage.py`) | there is no graphical UI to test | ✅ CLI |

### How tests are applied to each day

Tests are their own phase of the nightly run, planned by Opus and written by Sonnet, after the answers are in:

1. **Solve** as before: Opus plans → Sonnet implements → `aoc-check` → submit.
2. **Test plan (Opus):** a `## Test plan` section in `output/PLAN.md`, naming concrete cases and invariants
   for each applicable kind above.
3. **Test implementation (Sonnet):** `days/dayNN/tests/test_<kind>.py`, one file per kind.
4. **Run:** `aoc-test N`. If anything is red, Sonnet gets up to 2 fix rounds; a real bug is fixed in the
   solution, never by weakening the test.
5. **Publish only when green.** If it stays red, nothing is pushed and the e-mail says which kinds fail.
6. **Report:** the e-mail and `output/emails/` archive show passed / failed / skipped per kind, coverage,
   mutation score and benchmark times, and the cost split six ways: plan · implement · test plan ·
   test implement · review · fix (tokens and dollars per model).

**Supply chain and publishing**
| Tool | Impact over time |
|---|---|
| [pip-audit](https://github.com/pypa/pip-audit) (`uv run pip-audit`) | Known-vulnerable dependency versions are spotted before they are relied on: on every push, and weekly (`pip-audit` workflow), because new advisories appear without any commit. |
| [actionlint](https://github.com/rhysd/actionlint), [zizmor](https://github.com/zizmorcore/zizmor), [shellcheck](https://www.shellcheck.net) | The workflows and `.github/scripts/` are checked like code: invalid expressions, script injection, over-broad permissions and shell pitfalls fail the hooks and CI. |
| [typos](https://github.com/crate-ci/typos) over the whole repository | Docs, README and CLAUDE.md are spell-checked too, not only Python names (`docs/PROMPTS.md` is kept as typed). |
| `uv.lock` (sha256 per package) | Every install is byte-for-byte the reviewed one; a tampered package is refused. |
| `aoc-guard` | Secrets (real cookie / SMTP values), private keys, home paths, personal e-mails, puzzle inputs and verbatim puzzle text (≥ 120 characters of the day's `puzzle.md`) can never be committed: the staged files on every commit, every tracked file (`aoc-guard --all`) on every push and in CI, so bot commits that skip local hooks are still checked. See [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md). |
| [gitleaks](https://github.com/gitleaks/gitleaks) | Staged changes on every commit and the whole history on every push and in CI are scanned for secrets. |
| [prek](https://github.com/j178/prek) (`.pre-commit-config.yaml`) | The same hooks (lock check, guard, gitleaks, typos, actionlint, zizmor, shellcheck, gate, tests, pip-audit) run on every commit and push, and CI runs exactly that config, so no tool can be forgotten. |
| GitHub Actions `gate` | Every PR and push to `master` passes the same hooks on a clean Linux machine, and `master` is re-checked daily at 05:20 UTC (06:20 CET, after the nightly day PR) and on demand (`workflow_dispatch`): a day PR merged by `merge-day.sh` with the workflow's `GITHUB_TOKEN` triggers no push run, so without the schedule merged code would go unchecked; nightly day PRs are merged only when green and the review verdict is `REVIEW: CLEAN`. |
| GitHub Actions `AI review` ([claude-code-action](https://github.com/anthropics/claude-code-action), Sonnet) | Each PR gets inline review against `CLAUDE.md` and a naming checklist for problems no linter sees, ending in `REVIEW: CLEAN <sha>` or `REVIEW: CHANGES <sha>` for the head commit it reviewed (`review-verdict.sh` ignores a verdict for any other commit, so a stale CLEAN never merges new code); never on fork PRs. |
| `AI review` → `fix` job (day PRs only) | On `REVIEW: CHANGES` Claude applies the inline comments and pushes a `review-fix:` commit (at most 2), which re-runs gate and review; `.github/scripts/merge-day.sh` merges once both passed for the head commit. |

**Agent workflow**
| Mechanism | Impact over time |
|---|---|
| Edit hook (ruff fix + examples; Edit, Write, MultiEdit and NotebookEdit) and Stop hook (`aoc-check` + `aoc-lint` + `aoc-test N` for edited days; for edited repo code or gate configuration such as `pyproject.toml`, `tach.toml`, `days/conftest.py`, the same whole-repo `aoc-lint` and `aoc-test` that prek runs) | Claude cannot hand over code that fails tests or the gate, so quality doesn't depend on the prompt being followed. Files changed through Bash (sed, redirects, scripts) raise no edit event and are invisible to the hooks; prek's identical gate at commit time is what catches those. |
| `CLAUDE.md` rules (test first, evidence before claims, root cause before fixes, tidy first) | Every session works the same disciplined way, whoever or whatever starts it. |
| Opus plan → Sonnet implement, `output/PLAN.md` hand-off | Design decisions are written down and reviewable before code exists. |
| `aoc-check` / `aoc-scale` (60 s budget, complexity fit) | Slow algorithms are rejected by measurement, not discovered at midnight. |

**Refactoring and insight (manual)**
| Tool | Impact over time |
|---|---|
| [rope](https://github.com/python-rope/rope) | Modules are moved/renamed with every import rewritten, so restructuring is cheap enough to actually do. rope is a library with no command line (`python -m rope` fails): drive it from an editor plugin, or from `uv run python` with `rope.base.project.Project(".")` and `rope.refactor.rename.Rename` / `rope.refactor.move.create_move`. |
| [wily](https://github.com/tonybaloney/wily) | Maintainability and complexity are tracked per commit, so slow decay is visible as a trend. |
| pyreverse (from [pylint](https://github.com/pylint-dev/pylint)) | Package and class diagrams (Mermaid) show tangles that file-level metrics miss. |
| [pip-licenses](https://github.com/raimon49/pip-licenses) | `uv run pip-licenses --order=license` audits the licences of every locked dependency. |

Manual tools are listed with a one-line purpose in `settings().lint.manual_tools`; a dev dependency that is neither
run by the gate, the tests, the hooks or CI nor listed there fails `tests/lint/test_dev_dependencies.py`.

## Unattended use (`aoc-auto`)
Every night at 05:30 CET (= 23:30 AoC time, after people had 23.5 hours), per part, up to 4 rounds of:
Opus plans → Sonnet implements → `aoc-check` verifies (< 60s) → the script submits. Then the test phase: Opus
writes a test plan, Sonnet the tests, `aoc-test N` runs them (2 fix rounds), then the review loop below. Only a
green, cleanly reviewed day is published: as a `day/NN-<timestamp>` branch and pull request, which CI merges once
the gate is green and the AI review says `REVIEW: CLEAN`. Each run starts by
fast-forwarding from GitHub.
A STUCK implementer, a failing check or a wrong answer ("too high/low") goes back to Opus to revise
the plan in the next round (max 3 wrong submissions per part).
Email: **solved, with the round each part was solved in**, or **STUCK, with the reason and a
per-round history** (what failed in each round, each submitted answer and its verdict, cost per model).

### Review loop
After a green test phase (submit and `--rerun`, not `--no-submit`) the day is reviewed before it is published:
1. **Verify**: the runner runs `prek run --all-files` (lock check, guard, gitleaks, `aoc-lint`, `aoc-test`).
2. **Review**: a fresh, read-only Sonnet session (`AOC_PIPELINE__REVIEW_MODEL`) reviews the day's diff against
   HEAD plus its new files with `config/prompts/review.md` (CLAUDE.md as the standard, a naming checklist) and
   answers `{"findings": [{"path", "line", "problem", "fix"}]}`; unreadable JSON gets one retry, then counts as a
   finding.
3. **Fix**: a separate Sonnet fixer session gets the gate output and the findings (`config/prompts/review_fix.md`),
   fixes each one or rejects it with a reason (the next review sees the reason); then back to 1.

It stops when the gate is green and the review is clean, or after `AOC_PIPELINE__REVIEW_ROUNDS` (2) fix rounds;
then the day is not published and the e-mail's Review section lists the open findings. CI repeats the idea on
the day PR: `AI review` posts the verdict, its `fix` job pushes up to two `review-fix:` commits, and the PR is
merged only when the gate is green and the latest verdict is `REVIEW: CLEAN`.

### One-time setup
1. **AoC session cookie** (Chrome): adventofcode.com, logged in → ⌥⌘I → Application → Storage → Cookies →
   `https://adventofcode.com` → copy the `session` value. Then in Terminal (hidden prompt, not in shell history):
   `security add-generic-password -U -s aoc-session -a aoc -w`
2. **Settings**: `cp .env.example .env` (git-ignored) and set what you need. Every key is optional and
   overrides a typed default in `config/sections/`.
3. **Email**: any SMTP account, e.g. a Gmail bot with an app password. Either put `AOC_MAIL__SMTP_USER`,
   `AOC_MAIL__SMTP_PASSWORD` and `AOC_MAIL__MAIL_TO` in `.env`, or point `AOC_MAIL__ENV_FILE` at an existing dotenv
   file outside the repo that holds `SMTP_USER` / `SMTP_PASSWORD` / `MAIL_TO`.
4. Runtime limit: every part must finish in < 60s on the real input (`AOC_LIMITS__PART_TIMEOUT_S`).
5. Test: `uv run aoc-notify "AoC test" "hello"`, then `uv run aoc-auto 1 --no-submit`
6. Schedule: `uv run aoc-schedule install` (daily 05:30 CET = 23:30 AoC time, so people get 23.5 hours
   before the bot solves the day), `uv run aoc-schedule status`,
   `uv run aoc-schedule uninstall`. The Mac must be awake (on power, lid open or clamshell) and you logged in;
   a locked screen is fine. A run missed while asleep starts on wake.
7. Git hooks: `uv run prek install` (the gate on every commit, gitleaks, `aoc-guard --all` and pip-audit on every
   push). Needs `gitleaks`, `actionlint` and `shellcheck` on the PATH (e.g. `brew install gitleaks actionlint
   shellcheck`).
8. AI review: install the [Claude GitHub App](https://github.com/apps/claude) on this repository only, run
   `claude setup-token`, and store the token as the Actions secret `CLAUDE_CODE_OAUTH_TOKEN`.

Settings: one typed, validated pydantic-settings object (`config/settings.py`). Precedence: environment >
`.env` > defaults. Models, budgets, rounds, timeouts, schedule and limits are all `AOC_<SECTION>__<FIELD>` keys,
documented in `.env.example`. Long prompts live in `config/prompts/*.md`. Log: `logs/auto.log`.

## Manual tools
| command | what |
|---|---|
| `aoc-check N [--examples] [--diff] / --all` | one-line verification + regression |
| `aoc-scale N P --kw steps=1e3,2e3,4e3 --target 1e9` | fit O(n^k), extrapolate runtime |
| `aoc-peek N` | input stats without dumping it |
| `aoc input/puzzle/submit N [P ANS]` | AoC I/O; submit refuses known-bad guesses |
| `aoc-explore N` | run the day's `solution/explore.py` on the input, output capped |
| `aoc-lint [paths]` | the quality gate (whole repo without paths) |
| `aoc-test` | pytest with runtime type checks, random order and coverage |
| `aoc-guard [--all]` | secret / private-data scan of staged (or all) files |
| `aoc-auto [N] [--no-submit / --rerun]` | the unattended pipeline; `--rerun` re-solves offline against accepted answers |
| `aoc-publish N` | commit and push a day after manual edits (guarded) |
| `aoc-schedule install/status/uninstall` | the nightly launchd job |

Puzzle text, examples and inputs live in `days/dayNN/input/`, which is git-ignored (AoC asks that they aren't
redistributed).
