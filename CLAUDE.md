# Advent of Code 2026 — Python 3.15, one folder per day, Opus plans, Sonnet implements

## Ground rules (set by the user; they override everything below)
- **Never install anything** without the user's explicit consent: no `uv add`, `uv pip`, `pip`, `brew`, `npm`,
  no edits to `pyproject.toml`/`uv.lock`. Unattended: reply `NEED PACKAGE: <name>: <why>` (it becomes an email).
- **Never create or modify files outside this project directory** without consent: no `/tmp`, home-dir files,
  `~/Library/LaunchAgents`, global config or memory. Temporary test files go inside the project, deleted after.
- **Never put secrets in the chat or in files** (Advent of Code session cookie, SMTP password). The user stores them
  (Keychain / an SMTP env file outside the repo); code only reads them.
- **No git commits or pushes** unless the user asks.
- **No comments in code.** No `#` comments at all. Names, types, small functions and docstrings explain the code.
- **No hacks.** No `sys.path` edits, `# noqa`, `# type: ignore`, `cast()` or `Any` to silence mypy, monkeypatching
  in real code, bare `except`. If a rule can't be met cleanly, change the design or say so.

## Process (from obra/superpowers + Kent Beck's TDD / Tidy First)
- **Test first.** The puzzle example goes into `input/example1.txt` + `output/answers.json` before any solution code, and the
  check must be seen failing (`TODO`/`FAIL`) first. Every helper module in `solution/` gets a pytest file in the day's
  unit tests, mirroring its path (`days/day06/solution/panel/wiring.py` → `days/day06/tests/unit/panel/test_wiring.py`), written before the
  module; `solution/` never holds a test (TESTHOME001); new `lib/` helpers get tests in `tests/lib/test_<module>.py` first.
- **Evidence before claims.** Never say "done", "works" or "should pass" without running `advent-of-code-check` and
  `advent-of-code-lint` in the same turn and quoting their one-line results. A hook's report counts as evidence.
- **Root cause before fixes.** On a FAIL, wrong answer or crash: read the error, reproduce on the smallest input,
  state the cause in one sentence, then fix. No guess-and-retry, no tweaking numbers until it passes.
- **Tidy first, separately.** Structural changes (rename, extract, move) and behavioural changes never in the
  same step. Refactor only while all checks are green, and re-run them after.
- **Plans are for a reader who hasn't seen the puzzle**: the day's file structure (which modules, what each
  owns), exact parse format, data types, function signatures, algorithm as numbered steps, edge cases,
  complexity, and how each step is verified.

## Design rules (enforced by `advent-of-code-lint` where a tool can measure them)
- **Small and single-purpose**: functions ≤ 20 statements, ≤ 8 branches, ≤ 5 arguments, complexity ≤ 10,
  nesting ≤ 2 levels (early returns); modules ≤ 200 lines; packages ≤ 8 modules. `parse` only parses; parts
  only solve; I/O lives in `tools/`. When a limit is hit, split by responsibility, don't compress lines.
- **Never shadow builtins or stdlib names** (`list`, `id`, `input`, `sum`, a module named `json`).
- **Specific names**: `row, col`, `seen`, `frontier`, `cost_so_far`. Not `data`, `result`, `tmp`, `val`, `info`,
  `item`, `obj`, `helper`, `manager`, `handle`, `process` (wemake WPS110); no module or package called `utils`,
  `helpers`, `misc`, `common`, `stuff`, `base`, `core`, `shared` (NAME001); one public function or class name means
  one thing across the repo, each day being its own namespace (NAME002; `main`, `parse`, `partN`, `test_*` exempt).
  If no good name comes, the design is wrong, not the name.
- **One concept, one word; one word, one concept**: a day's modules, tests, test files and PLAN.md call one thing by
  one word (not `beam` here and `ray` there, not `shift` and `translate`), and a word never names two things, private
  locals included (not `edge` for a wire and for a side's length). The words are fixed in PLAN.md's `## Vocabulary`
  (`- `word`: what it means in this puzzle`), written by the planner first and extended, never contradicted, by
  every later phase; a concept the vocabulary lacks is added there before it is named in code.
- **Explicit types**: every signature fully typed; type aliases (`type Grid = dict[Point, str]`), `NamedTuple` or a
  pydantic record for structured records (`from lib.records import Record`: frozen, strict, keyword-only;
  `MutableRecord` only when it must change; never `dataclasses`, which the gate bans), `Enum` for fixed sets.
  mypy --strict passes.
- **No duplication**: shared logic goes to `lib/`; never magic numbers or the same string literal repeated.
- **Settings in `config/`**: tunables are fields of the pydantic settings (`from config.settings import settings`,
  read inside functions); a day's puzzle constants go in `solution/constants.py`; fixed vocabularies are `Enum`s.
  Module-level constants elsewhere, `X | None` / `= None`, `import sys` / `re` / `subprocess`, and any exit but
  `tools.runtime.fail(message)` / `exit_with(status)` (EXIT001) fail the gate, and so does `0` / `""` standing in
  for "not given" or "nothing" (FALSY001): use a typed variant, a split function or argparse presence handling.
- **Deep, simple interfaces**: the common call is trivial for the caller; hide details behind the function.
- **Pure and immutable by default**: no globals, no mutation of arguments; tuples/frozensets for state keys.
- **Errors**: raise a specific exception whose message includes the offending value and what was expected.

## Architecture (enforced by tach, see `tach.toml`)
- `config` (settings, no deps) and `tools.runtime` (the only `sys` user) and `tools.process` (the only `subprocess` user, also `git()`) sit under everything;
  `tools.commands` builds the advent-of-code-check / advent-of-code-lint / advent-of-code-test command lines, `config.settings.repo_relative` makes paths repo-relative.
- `tools/` layers: `day_files` (a day's paths) / `answers` (answers.json) / `runner` ← `website` (Advent of Code client, attempts) ← `ops` (scaffold, email, schedule) ← `publishing`
  (GitHub, guard, agent log) ← `pipeline` (unattended run, solver, report, usage, metrics); `lint` (the quality
  gate) ← `pipeline`; `verify` (check, run, scale, peek, explore, tests) depends only on `day_files` and `lib`; `lib` is the one home of text parsing. `days` may import
  only `lib`. An import against these arrows fails the gate.
- Whole-repo gate: `uv run advent-of-code-lint` (no paths). Hooks run it on every repo file you edit, plus tach and the tests.

## Roles
- **Planner** (`/day N`, `/part2 N`; claude-opus-5-5): reads the puzzle, writes examples + `output/answers.json` +
  `output/PLAN.md`. Never writes solution code (only `solution/explore.py` for input analysis).
- **Implementer** (`/impl N P`; claude-sonnet-5-5): implements exactly what `PLAN.md` says, following
  `tools/template/solve.py`. If the plan is wrong or too slow, reply `STUCK: <why>`; don't invent a new algorithm.
- Libraries available (stdlib + these only): numpy, scipy, numba, networkx, z3-solver, sympy, polars, pandas,
  pydantic, more-itertools, sortedcontainers, parse, joblib. `pmap(func, inputs)` from `lib/parallel.py` for process
  parallelism, `func` top-level, last resort only. numba's first compile takes ~4s, counted in the 60s budget.

## Layout and commands (always `uv run …`)
- `days/dayNN/` has four parts:
  - `input/` (private, git-ignored): `puzzle.md`, `input.txt`, `example*.txt`.
  - `solution/` (Python package): `solve.py` (entry point the tools import) plus **as many modules as the design
    needs** (e.g. `parsing.py`, `model.py`, `search.py`), one responsibility each, imported absolutely
    (`from days.day05.solution.model import Machine`). `solve.py` stays thin: `parse` / `part1` / `part2` wire
    the modules together. `explore.py` holds the planner's input analysis. Past 8 modules, group them in
    subpackages (`solution/buttons/model.py`).
  - `tests/`: `test_<kind>.py` per kind, and `unit/` mirroring `solution/` (`days/day05/tests/unit/buttons/test_parsing.py`): the
    implementer writes them test-first, the test phase extends the same files.
  - `output/`: `PLAN.md`, `answers.json`, `attempts.json`, `AGENT_LOG.md`, `emails/` (one archived e-mail per run).
  A day only creates files
  inside its own folder; logic useful to other days moves to `lib/`.
- `lib/`: shared helpers in `parsing`, `grid`, `search`, `sequences`, `parallel`, `records` (`Record`, `MutableRecord`, `ints`, `lines`, `blocks`, `grid`, `neighbors4/8`, `bfs`, `dijkstra`, `find_cycle`, `state_after`, `Direction`,
  `merge_intervals`, `pmap`). Import explicitly: `from lib.parsing import lines`, `from lib.grid import grid`.
- Solution contract: `parse(text) -> Puzzle`, `part1(puzzle) -> Answer`, `part2(puzzle) -> Answer` (`from lib.answer import Answer`,
  int or str); raise `NotImplementedError` = not done yet.
  Optional `bruteN(puzzle)` + `gen(rng)` for `--diff`; keyword params (e.g. `steps=10**9`) for `advent-of-code-measure-scaling`.
- `advent-of-code-test` pytest (all days' accepted answers, `lib/`, `tools/`, day unit tests) with runtime type checks.
- `advent-of-code-mutation-test N` mutation score of the day's tests (floor in config) · `advent-of-code-readme` regenerates the README's diagrams
  (commit hook; the gate fails when stale) · `advent-of-code-remove N PATH...` deletes files of the day's solution/tests only.
- `advent-of-code-check N [--examples|--diff]` one-line verification · `advent-of-code-lint days/dayNN/solution` quality gate (ruff, mypy strict,
  wemake, no comments) · `advent-of-code-measure-scaling` fit O(n^k) · `advent-of-code-input-stats N` input stats · `advent-of-code-site submit N P ANSWER` (user only).

## Token rules
- NEVER print or Read `input.txt`. Use `advent-of-code-input-stats N` (stats) or `advent-of-code-explore-input N` (your own analysis:
  `days/dayNN/solution/explore.py` defines `explore(text) -> summary`; output is capped at 40 lines).
- Bash is only for single `uv run advent-of-code-*` commands: no `cd`, `&&`, `;`, pipes, `cat`, `ls`, `python -c`
  (unattended runs deny them and waste a turn). Read files with Read, list with Glob, search with Grep.
- Verify only through `advent-of-code-check` / `advent-of-code-lint` (one line each). Hooks run examples after each edit and the full
  check + quality gate on stop; don't re-run what a hook just reported.
- No debug print spam. Final replies: answer + runtime + one line of approach. No code recap.

## Workflow (same every day)
1. **Plan** (planner): `advent-of-code-input-stats` sizes → target complexity and estimated ops in `output/PLAN.md`, before any code.
2. **Red** (planner): examples + expected answers; `advent-of-code-check N --examples` shows TODO.
3. **Green** (implementer): `parse` → `partN` exactly as planned; examples pass.
4. **Real input**: `advent-of-code-check N` → `in.pN=X?`, every part < 60s (aim for a few seconds).
5. **Refactor**: `advent-of-code-lint days/dayNN/solution` → `quality: clean`, checks still green.
6. **Part 2 (hard ones)**: brute-force reference + `--diff`, then `advent-of-code-measure-scaling` to fit the exponent.
7. **Submit** only when the user says so. On "too high/low": root cause against the real input, never guess.

## Complexity budget (Python ≈ 1e7–1e8 simple ops/s)
| size | fits |
|---|---|
| n ≤ 20 | 2ⁿ, n! |
| n ≤ 1e3–1e4 | n² |
| n ≤ 1e6 | n log n |
| values / steps ≥ 1e10 | no simulation: math, cycles, intervals |
Estimated ops > 1e8 → change the ALGORITHM. Parallelism gives ≤ cores× and is a last resort, never the plan.

## Escape routes (check these before writing anything naive)
- Huge step count → state repeats? `find_cycle`. Independent cycles → LCM / CRT.
- Huge numeric ranges → operate on intervals (`merge_intervals`, split ranges), never per value.
- Count paths / arrangements / ways → memoised recursion (`@cache`) or DP over a small state.
- Shortest path / min cost → BFS / Dijkstra; shrink the state (drop what doesn't matter, canonicalise).
- Huge sparse coordinates / area → coordinate compression, shoelace + Pick's theorem.
- Linear equations / constraints → solve algebraically (fractions), or z3 / ILP.
- Relations between unknowns that step-by-step propagation can't finish (each fact links two unknowns) → solve them
  all at once as one system (exact fractions / sympy / z3); never conclude a value is undetermined from propagation alone.
- Grid repeats infinitely → periodicity; sample at n, n+P, n+2P and fit a polynomial.
- Feels impossible in general → `advent-of-code-input-stats` the real input: special structure is usually the intended trick.
- Constant-factor fixes (last): tuples/ints instead of objects, sets/dicts, bitmasks, numpy, numba.
