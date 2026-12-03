# Advent of Code 2026 — Python 3.15, one folder per day, Opus plans, Sonnet implements

## Ground rules (set by the user; they override everything below)
- **Never install anything** without the user's explicit consent: no `uv add`, `uv pip`, `pip`, `brew`, `npm`,
  no edits to `pyproject.toml`/`uv.lock`. Unattended: reply `NEED PACKAGE: <name>: <why>` (it becomes an email).
- **Never create or modify files outside this project directory** without consent: no `/tmp`, home-dir files,
  `~/Library/LaunchAgents`, global config or memory. Temporary test files go inside the project, deleted after.
- **Never put secrets in the chat or in files** (AoC session cookie, SMTP password). The user stores them
  (Keychain / an SMTP env file outside the repo); code only reads them.
- **No git commits or pushes** unless the user asks.
- **No comments in code.** No `#` comments at all. Names, types, small functions and docstrings explain the code.
- **No hacks.** No `sys.path` edits, `# noqa`, `# type: ignore`, `cast()` or `Any` to silence mypy, monkeypatching
  in real code, bare `except`. If a rule can't be met cleanly, change the design or say so.

## Process (from obra/superpowers + Kent Beck's TDD / Tidy First)
- **Test first.** The puzzle example goes into `input/example1.txt` + `output/answers.json` before any solution code, and the
  check must be seen failing (`TODO`/`FAIL`) first. New `lib/` helpers get a failing test first too.
- **Evidence before claims.** Never say "done", "works" or "should pass" without running `aoc-check` and
  `aoc-lint` in the same turn and quoting their one-line results. A hook's report counts as evidence.
- **Root cause before fixes.** On a FAIL, wrong answer or crash: read the error, reproduce on the smallest input,
  state the cause in one sentence, then fix. No guess-and-retry, no tweaking numbers until it passes.
- **Tidy first, separately.** Structural changes (rename, extract, move) and behavioural changes never in the
  same step. Refactor only while all checks are green, and re-run them after.
- **Plans are for a reader who hasn't seen the puzzle**: the day's file structure (which modules, what each
  owns), exact parse format, data types, function signatures, algorithm as numbered steps, edge cases,
  complexity, and how each step is verified.

## Design rules (enforced by `aoc-lint` where a tool can measure them)
- **Small and single-purpose**: functions ≤ ~20 lines, cyclomatic complexity ≤ 10, nesting ≤ 2 levels
  (early returns). `parse` only parses; parts only solve; I/O lives in `tools/`.
- **Specific names**: `row, col`, `seen`, `frontier`, `cost_so_far`. Not `data`, `result`, `tmp`, `val`, `info`.
  If no good name comes, the design is wrong, not the name.
- **Explicit types**: every signature fully typed; type aliases (`type Grid = dict[Point, str]`), `NamedTuple`/
  `dataclass(frozen=True)` for structured records, `Enum` for fixed sets. mypy --strict passes.
- **No duplication**: shared logic goes to `lib/aoc.py`; constants are named, never magic numbers.
- **Deep, simple interfaces**: the common call is trivial for the caller; hide details behind the function.
- **Pure and immutable by default**: no globals, no mutation of arguments; tuples/frozensets for state keys.
- **Errors**: raise a specific exception whose message includes the offending value and what was expected.

## Roles
- **Planner** (`/day N`, `/part2 N`; claude-opus-5-5): reads the puzzle, writes examples + `output/answers.json` +
  `output/PLAN.md`. Never writes solution code (only `solution/explore.py` for input analysis).
- **Implementer** (`/impl N P`; claude-sonnet-5-5): implements exactly what `PLAN.md` says, following
  `tools/template/solve.py`. If the plan is wrong or too slow, reply `STUCK: <why>`; don't invent a new algorithm.
- Libraries available (stdlib + these only): numpy, scipy, numba, networkx, z3-solver, sympy, polars, pandas,
  pydantic, more-itertools, sortedcontainers, parse, joblib. `pmap(func, inputs)` from `lib/aoc.py` for process
  parallelism, `func` top-level, last resort only. numba's first compile takes ~4s, counted in the 60s budget.

## Layout and commands (always `uv run …`)
- `days/dayNN/` has three parts:
  - `input/` (private, git-ignored): `puzzle.md`, `input.txt`, `example*.txt`.
  - `solution/` (Python package): `solve.py` (entry point the tools import) plus **as many modules as the design
    needs** (e.g. `parsing.py`, `model.py`, `search.py`), one responsibility each, imported absolutely
    (`from days.day05.solution.model import Machine`). `solve.py` stays thin: `parse` / `part1` / `part2` wire
    the modules together. `explore.py` holds the planner's input analysis.
  - `output/`: `PLAN.md`, `answers.json`, `attempts.json`, `AGENT_LOG.md`, `emails/` (one archived e-mail per run).
  A day only creates files
  inside its own folder; logic useful to other days moves to `lib/`.
- `lib/aoc.py`: shared helpers (`ints`, `lines`, `blocks`, `grid`, `nbrs4/8`, `bfs`, `dijkstra`, `find_cycle`,
  `merge_intervals`, `pmap`). Import explicitly: `from lib.aoc import lines, grid`.
- Solution contract: `parse(text) -> Puzzle`, `part1(puzzle)`, `part2(puzzle)`; return `None` = not done yet.
  Optional `bruteN(puzzle)` + `gen(rng)` for `--diff`; keyword params (e.g. `steps=10**9`) for `aoc-scale`.
- `aoc-check N [--examples|--diff]` one-line verification · `aoc-lint days/dayNN/solution` quality gate (ruff, mypy strict,
  wemake, no comments) · `aoc-scale` fit O(n^k) · `aoc-peek N` input stats · `aoc submit N P ANSWER` (user only).

## Token rules
- NEVER print or Read `input.txt`. Use `aoc-peek N` (stats) or `aoc-explore N` (your own analysis:
  `days/dayNN/solution/explore.py` defines `explore(text) -> summary`; output is capped at 40 lines).
- Bash is only for single `uv run aoc-*` commands: no `cd`, `&&`, `;`, pipes, `cat`, `ls`, `python -c`
  (unattended runs deny them and waste a turn). Read files with Read, list with Glob, search with Grep.
- Verify only through `aoc-check` / `aoc-lint` (one line each). Hooks run examples after each edit and the full
  check + quality gate on stop; don't re-run what a hook just reported.
- No debug print spam. Final replies: answer + runtime + one line of approach. No code recap.

## Workflow (same every day)
1. **Plan** (planner): `aoc-peek` sizes → target complexity and estimated ops in `output/PLAN.md`, before any code.
2. **Red** (planner): examples + expected answers; `aoc-check N --examples` shows TODO.
3. **Green** (implementer): `parse` → `partN` exactly as planned; examples pass.
4. **Real input**: `aoc-check N` → `in.pN=X?`, every part < 60s (aim for a few seconds).
5. **Refactor**: `aoc-lint days/dayNN/solution` → `quality: clean`, checks still green.
6. **Part 2 (hard ones)**: brute-force reference + `--diff`, then `aoc-scale` to fit the exponent.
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
- Grid repeats infinitely → periodicity; sample at n, n+P, n+2P and fit a polynomial.
- Feels impossible in general → `aoc-peek` the real input: special structure is usually the intended trick.
- Constant-factor fixes (last): tuples/ints instead of objects, sets/dicts, bitmasks, numpy, numba.
