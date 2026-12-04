# Day 02 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution/solve.py`: entry point; `parse`, `part1`, `part2` wire `colors.py` together. Stays thin.
- `solution/constants.py`: the only module-level constants: `COLOR_LETTERS: Final = "roygbv"`,
  `CYCLE_LENGTH: Final = len(COLOR_LETTERS)`.
- `solution/colors.py` (test first in `solution/test_colors.py`): the colour cycle and distance rule. No module constants here.
  - `class Color(IntEnum)`: `RED = 0, ORANGE = 1, YELLOW = 2, GREEN = 3, BLUE = 4, VIOLET = 5`
    (order of the repeating waypoint pattern `r o y g b v`).
  - `def color_of(letter: str) -> Color` — `COLOR_LETTERS.find(letter)`; `-1` → `ValueError(f"unknown colour letter {letter!r}, expected one of {COLOR_LETTERS!r}")`.
  - `def distance(current: Color, target: Color) -> int` — `(target - current - 1) % CYCLE_LENGTH + 1`.
    Always in 1..6; same colour → 6 (next waypoint of the same colour, never 0).
  - `def total_distance(program: Sequence[Color], start: Color = Color.RED) -> int` — walk the program.

## Part 1
- Problem in one sentence: an infinite strip of waypoints coloured `roygbv roygbv …`; the robot starts on a red
  one; each program letter moves it forward to the *next* waypoint of that colour (strictly ahead). Sum the distances.
- Input size (from peek): one line, 997 letters, charset here `bgorv` (no `y` in the real input, but support all 6).
- Parse format → types: `type Program = tuple[Color, ...]`; `type Puzzle = Program`.
  `parse(text) = tuple(color_of(ch) for ch in text.strip())`. Ignore the trailing newline only (use `.strip()`).
- Target complexity / est. ops: O(n), ~1e3 ops. Trivial.
- Algorithm:
  1. `parse` → `Program`.
  2. `total_distance(program)`: `current = START`, `travelled = 0`; for each `target`: `travelled += distance(current, target)`,
     `current = target`. Return `travelled`. (A plain loop is fine; or `sum(distance(a, b) for a, b in pairwise((START, *program)))`
     with `itertools.pairwise` — preferred, no mutation.)
  3. `part1(puzzle) = total_distance(puzzle)`.
- Worked check (`obbvb`, indices r0 o1 y2 g3 b4 v5): r→o 1, o→b 3, b→b 6, b→v 1, v→b 5 → 16.
- Examples: ex1 `obbvb`=16, ex2 `roygbv`=11, ex3 `vbgyor`=30, ex4 `vvvvvv`=35 (p1). ex5–8 are part-2 only (p1 null).
- Edge cases / traps: same colour is distance 6, not 0; modulo of a negative must use Python `%` (already non-negative);
  `part2` raises `NotImplementedError` until planned (no `None`).

## Part 2
- Problem in one sentence: reorder the same multiset of colours greedily — at each step, from the current colour,
  pick the remaining colour with the **largest** `distance(current, target)` (same colour = 6 first, then the colour
  just before it in the cycle = 5, then 4, …); sum the distances of that reordered program, starting on RED.
  The greedy rule *is* the puzzle's definition (not an optimisation to prove). Distances from one colour to the six
  colours are all different (1..6), so there are never ties.
- What scaled up (×?): nothing — same 997-letter input; only the ordering rule changed.
- Naive cost (ops / extrapolated time): step-by-step greedy, each step scans 6 candidates → ~6e3 ops. Trivial.
- Escape route: none needed.
- Target complexity / est. ops (< 60s hard limit): O(6·n) ≈ 6e3 ops, microseconds.
- File structure changes: add to `solution/colors.py` (reuse `Color`, `distance`, `total_distance`; start colour is `Color.RED`):
  - `type ColorCounts = Counter[Color]` (from `collections`).
  - `def farthest_available(current: Color, remaining: ColorCounts) -> Color` — the colour `c` with
    `remaining[c] > 0` maximising `distance(current, c)`; i.e. `max((c for c in Color if remaining[c] > 0), key=lambda c: distance(current, c))`.
    Empty `remaining` → `ValueError(f"no colours remaining to move from {current.name}")`.
  - `def greedy_order(program: Sequence[Color], start: Color = Color.RED) -> tuple[Color, ...]` — the rearranged program.
  - `solve.py`: `part2(puzzle) = total_distance(greedy_order(puzzle))`.
- Algorithm (numbered steps):
  1. `remaining = Counter(program)` (a local copy; never mutate the argument).
  2. `current = start`; `order: list[Color] = []`.
  3. Repeat `len(program)` times: `nxt = farthest_available(current, remaining)`; `remaining[nxt] -= 1`;
     `order.append(nxt)`; `current = nxt`.
  4. Return `tuple(order)`; `part2` feeds it to the existing `total_distance` (starting from RED).
  (Equivalent closed form if a loop-free version is preferred: once at colour c the robot uses up *all* of c at 6 each,
  then steps back to the nearest earlier colour in the cycle that still has letters. Either is fine; the step loop is
  simpler to read — implement that.)
- Worked check (`rybryb`; r=0,y=2,b=4; counts r2 y2 b2): from r: r(6), r(6); r gone → b dist 4 vs y dist 2 → b(4);
  b(6); then y: b→y dist 4, y(6). Order `rrbbyy`, total 6+6+4+6+4+6 = 32 ✓.
  `vrvbvg` → `rvvvbg`: r6, r→v 5, v6, v6, v→b 5, b→g 5 = 33 ✓.
- Examples: ex5 `rybryb`=32, ex6 `vrvbvg`=33, ex7 `groovyyoyo`=55, ex8 `roygbvroygbvroygbv`=103 (p2, already in answers.json).
  ex1–4 p2 stay `null`.
- Edge cases / traps: the real input has no `y` — `farthest_available` must skip zero-count colours (Counter returns 0
  for missing keys, fine); start is RED even if the program has no `r`; don't confuse "farthest" with min distance.
- Verification: `uv run aoc-check 2 --examples` (ex5–8), then `uv run aoc-check 2`. `--diff` vs brute2: **no** —
  n is tiny and the rule is a direct definition, nothing to cross-check. Scale command: none (no size/steps parameter).
