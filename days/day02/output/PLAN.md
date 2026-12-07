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
- Verification: `uv run advent-of-code-check 2 --examples` (ex5–8), then `uv run advent-of-code-check 2`. `--diff` vs brute2: **no** —
  n is tiny and the rule is a direct definition, nothing to cross-check. Scale command: none (no size/steps parameter).

## Test plan
All files go in `days/day02/tests/` (package already exists). Import from `days.day02.solution.solve`
(`parse`, `part1`, `part2`), `days.day02.solution.colors` (`Color`, `color_of`, `distance`, `farthest_available`,
`greedy_order`, `total_distance`) and `days.day02.solution.constants` (`COLOR_LETTERS`, `CYCLE_LENGTH`).
Mark each module with `pytestmark = pytest.mark.<kind>` as `solution/test_colors.py` does. Literal strings and
numbers used more than once become `Final` module names (no repeated literals, no magic numbers beyond test data).
Answers compare as `str(partN(puzzle)) == str(expected)` (answers.json stores ints for examples, strings for input).
Helper for tests: `program_of(letters: str) -> tuple[Color, ...] = tuple(color_of(ch) for ch in letters)`.

### smoke — `tests/test_smoke.py`
1. `import days.day02.solution.solve as solve_module`; `callable(solve_module.parse)`, `part1`, `part2` are callable.
2. `parse("obbvb\n")` (the content of the smallest example, as a literal) is a `tuple`, length 5, every element
   `isinstance(_, Color)`, and equals `(ORANGE, BLUE, BLUE, VIOLET, BLUE)`.

### unit — `tests/test_unit.py`
`color_of`:
1. Parametrised over `zip("roygbv", Color)`: `color_of(letter) is color`.
2. `color_of("x")` raises `ValueError` matching `'x'` and `roygbv` (**only literal case hitting the error branch**
   of `color_of` besides fuzz).
3. `color_of("R")` raises `ValueError` (case-sensitive).
`distance` (parametrised table):
4. `(RED, ORANGE) → 1`, `(RED, BLUE) → 4`, `(RED, RED) → 6`, `(ORANGE, RED) → 5`, `(VIOLET, RED) → 1`,
   `(VIOLET, BLUE) → 5`, `(BLUE, ORANGE) → 3`, `(YELLOW, ORANGE) → 5`.
`total_distance`:
5. `total_distance(())` → `0`.
6. `total_distance((RED,))` → `6`; `total_distance((ORANGE,))` → `1`.
7. `total_distance(program_of("obbvb"))` → `16` (worked check 1+3+6+1+5).
8. `total_distance((ORANGE,), start=VIOLET)` → `2` (non-default start).
`farthest_available`:
9. `farthest_available(RED, Counter({YELLOW: 1, BLUE: 1}))` → `BLUE`.
10. `farthest_available(ORANGE, Counter({ORANGE: 1, RED: 3}))` → `ORANGE` (same colour = 6 beats 5).
11. `farthest_available(GREEN, Counter({RED: 0, YELLOW: 2}))` → `YELLOW` (zero count skipped).
12. `farthest_available(RED, Counter())` raises `ValueError` matching `RED`. **Only case covering the
    empty-`remaining` branch**: `greedy_order` never reaches it.
13. Argument not mutated: `remaining = Counter({BLUE: 2})`; after the call `remaining == Counter({BLUE: 2})`.
`greedy_order`:
14. `greedy_order(())` → `()`.
15. `greedy_order(program_of("rybryb"))` → `program_of("rrbbyy")`.
16. `greedy_order(program_of("vrvbvg"))` → `program_of("rvvvbg")`.
17. `greedy_order(program_of("ob"))` → `program_of("bo")`.
18. `greedy_order(program_of("ob"), start=ORANGE)` → `program_of("ob")` (from orange: o=6 beats b=3).
19. Input not mutated: a `list` `[ORANGE, BLUE]` passed in stays `[ORANGE, BLUE]`.

### functional — `tests/test_functional.py`
Parametrised `(text, p1, p2)`, all through `parse` → `part1` / `part2`, values computed by hand:
1. `"r\n"` → p1 `6`, p2 `6`.
2. `"o"` → p1 `1`, p2 `1`.
3. `"rv"` → p1 `11` (6+5), p2 `11` (r6, v5).
4. `"vr"` → p1 `6` (5+1), p2 `11`.
5. `"ob"` → p1 `4` (1+3), p2 `7` (b4, b→o 3).
6. `"yo"` → p1 `7` (2+5), p2 `7` (y2, o5).
7. `"gg"` → p1 `9` (3+6), p2 `9`.
8. `"\n"` (empty program) → p1 `0`, p2 `0`.
9. `"  ob \n"` → same as case 5 (`strip` removes surrounding whitespace).

### acceptance — `tests/test_acceptance.py`
1. Parametrised over `example1.txt` … `example8.txt`: `text = day_files.text(name)`,
   `expected = day_files.answers()[name]`; for each `part, answer` in `expected.items()` (`"p1"` → `part1`,
   `"p2"` → `part2`, via a dict of the two functions keyed by part name), assert
   `str(solver(parse(text))) == str(answer)`. Nulls are already dropped by the fixture, so ex1–4 check only p1,
   ex5–8 only p2. Never copy the numbers into the test.

### property — `tests/test_property.py`
Strategies: `colors = st.sampled_from(Color)`; `programs = st.lists(colors, max_size=12).map(tuple)`;
`letters = st.text(alphabet=COLOR_LETTERS, max_size=12)`. Every test `@settings(max_examples=50)`.
1. Round trip: for `s` in `letters`, `"".join(COLOR_LETTERS[c] for c in parse(s)) == s`.
2. `distance` range and landing: for `a, b` in `colors`, `1 <= distance(a, b) <= CYCLE_LENGTH` and
   `(a + distance(a, b)) % CYCLE_LENGTH == b`.
3. Brute-force agreement (part 1): for `s` in `letters`, simulate on the explicit strip
   `strip = COLOR_LETTERS * (CYCLE_LENGTH * (len(s) + 1))`, `position = 0`; for each letter
   `position = strip.index(letter, position + 1)`; `part1(parse(s)) == position`.
4. Bounds: for `p` in `programs`, `len(p) <= total_distance(p) <= CYCLE_LENGTH * len(p)`, same for `part2(p)`.
5. Additivity: for `p, q` in `programs` with `p` non-empty (`st.lists(colors, min_size=1, max_size=12)`),
   `total_distance(p + q) == total_distance(p) + total_distance(q, start=p[-1])`.
6. `greedy_order` is a permutation: `Counter(greedy_order(p)) == Counter(p)` and `len` equal.
7. Order independence of part 2: for `p` in `programs` and `st.permutations(p)` (use `st.data()` to draw the
   permutation), `part2(permuted) == part2(p)`.
8. `farthest_available` is maximal: for `current` in `colors` and `counts` =
   `st.dictionaries(colors, st.integers(1, 3), min_size=1).map(Counter)`, the result `best` has
   `counts[best] > 0` and `distance(current, best) >= distance(current, c)` for every `c` with `counts[c] > 0`.
9. Greedy step rule: for `p` in `programs` non-empty, with `order = greedy_order(p)` and the running
   `remaining = Counter(p)`, each `order[i]` equals `farthest_available(previous, remaining)` before decrementing
   (`previous` starts at `RED`) — i.e. the brute re-run of the rule agrees.

### fuzz — `tests/test_fuzz.py`
Documented exception: `ValueError` (from `color_of`). Both `@settings(max_examples=50)`.
1. `st.text(max_size=30)`: `parse(text)` either raises `ValueError` or returns a `tuple` whose elements are all
   `Color`; nothing else (any other exception fails the test).
2. `st.text(alphabet="roygbvx \n\t", max_size=30)`: if `text.strip()` contains only `roygbv` letters,
   `parse` returns a tuple of length `len(text.strip())`; otherwise it raises `ValueError`.

### regression — `tests/test_regression.py`
No rejected answers in `attempts.json` (all `right`), so only accepted-answer cases:
1. `day_files.text("input.txt")` parsed once; `str(part1(puzzle)) == str(day_files.answers()["input.txt"]["p1"])`.
2. Same for `part2` / `"p2"`.

### performance — not applicable: n ≈ 1e3, both parts run in ~0.00s.
### contract — not applicable: no deal contracts declared.
### component — not applicable: colors.py is pinned by its unit tests and solve.py only wires it, which the functional tests cover.

### Coverage map
- `solve.py`: every line via functional + acceptance.
- `colors.py` `color_of` error branch: unit 2–3 and fuzz 1–2.
- `colors.py` `farthest_available` empty-`remaining` raise: **unit 12 only**.
- `greedy_order` / `total_distance` empty input paths: unit 5, 14 and functional 8.
- `constants.py`: by import.
