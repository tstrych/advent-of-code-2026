# Advent of Code 2026 — Python, one folder per day

## Layout
- `days/dayNN/`: `solution.py`, `PLAN.md`, `answers.json`, `example*.txt`, `input.txt`, `puzzle.md`
- `lib/aoc.py`: shared helpers (`ints`, `lines`, `blocks`, `grid`, `nbrs4/8`, `bfs`, `dijkstra`, `find_cycle`, `merge_intervals`). Reuse them; add new general helpers here, not in a day.
- Solution contract: `parse(text)`, `part1(data)`, `part2(data)`. Return `None` = not done yet.
  Optional: `bruteN(data)` + `gen(rng)` for diff tests; keyword params (e.g. `steps=10**9`) for scale tests.
- `answers.json`: `{"example1.txt": {"p1": ..., "p2": ...}, "input.txt": {...}}`. Correct submissions are written to `input.txt` automatically and become regression tests.

## Token rules
- NEVER print or Read `input.txt`. Use `uv run tools/peek.py N` (stats) or `head -c 300`.
- Run verification only through `uv run tools/check.py N` (one line). Hooks already run the examples after each edit and the full check when you stop, so don't re-run what a hook just reported.
- No debug print spam: print counts or a small slice only.
- Final replies: answer + runtime + ≤1 line of approach. No code recap.

## Roles: Opus plans, Sonnet implements (PLAN.md is the hand-off)
- **Planner** (`/day N`, `/part2 N`; claude-opus-5-5): reads the puzzle, writes examples + `answers.json` + `PLAN.md`. Never writes `solution.py`.
- **Implementer** (`/impl N P`; claude-sonnet-5-5): implements exactly what `PLAN.md` says. If the plan is wrong or too slow, reply `STUCK: <why>`, don't invent a new algorithm.
- Python env: uv, Python 3.15. Always `uv run ...`. Installed (use only these + stdlib):
  numpy, scipy (optimize/milp, sparse graphs), numba (`@njit` hot loops; ~4s first compile, cached after),
  networkx, z3-solver, sympy, polars/pandas, pydantic, more-itertools, sortedcontainers, parse, joblib.
  Parallelism: `pmap(fn, items)` from `lib/aoc.py` (processes; `fn` must be top-level). Last resort only.
- **Never install packages** or edit `pyproject.toml`/`uv.lock`. If one is truly needed, reply
  `NEED PACKAGE: <name>: <why stdlib + installed libs fail>` and stop; the user approves by email.

## Daily workflow (same every day)
1. **Plan first** (planner): fill `PLAN.md` from `peek` sizes. State the target complexity and estimated ops BEFORE code.
2. **Example first** (planner): example in `example1.txt`, expected answer in `answers.json`.
3. **Code** (implementer): `parse` → `partN`. Keep the hook green.
4. **Real input**: `tools/check.py N` → `in.pN=X?`. Every part must run in < 60s (hard limit; aim for a few seconds).
5. **Part 2 (hard ones)**: brute-force reference + `--diff`, then `tools/scale.py` to fit the exponent.
6. **Submit** only when the user says so: `uv run tools/aoc_api.py submit N P ANSWER` (it refuses repeated or impossible guesses). On "too high/low", re-check assumptions against the input; don't guess.

## Complexity budget (Python ≈ 1e7–1e8 simple ops/s)
| size | fits |
|---|---|
| n ≤ 20 | 2ⁿ, n! |
| n ≤ 1e3–1e4 | n² |
| n ≤ 1e6 | n log n |
| values / steps ≥ 1e10 | no simulation: math, cycles, intervals |
Estimate ops > 1e8 → change the ALGORITHM. Parallelism gives ≤ 10× and is a last resort, never the plan.

## Escape routes (check these before writing anything naive)
- Huge step count → state repeats? `find_cycle`. Independent cycles → LCM / CRT.
- Huge numeric ranges → operate on intervals (`merge_intervals`, split ranges), never per value.
- Count paths / arrangements / ways → memoised recursion (`@cache`) or DP over a small state.
- Shortest path / min cost → BFS / Dijkstra; shrink the state (drop what doesn't matter, canonicalise).
- Huge sparse coordinates / area → coordinate compression, shoelace + Pick's theorem.
- Linear equations / constraints → solve algebraically (fractions), or z3 / ILP.
- Grid repeats infinitely → periodicity; sample at n, n+P, n+2P and fit a polynomial.
- Feels impossible in general → `peek` the real input: special structure is usually the intended trick.
- Constant-factor fixes (last): tuples/ints instead of objects, sets/dicts, bitmasks, numpy, avoid deepcopy.
