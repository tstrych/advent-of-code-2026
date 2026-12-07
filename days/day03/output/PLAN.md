# Day 03 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution/solve.py`: entry point; `parse`, `part1`, `part2` only wire `squares.py` together. Stays thin.
- `solution/constants.py`: `TREE: Final = "#"` (the only puzzle constant).
- `solution/squares.py` (test first in `solution/test_squares.py`): tree set + square counting.
  - `type Trees = frozenset[Point]` (`Point` = `(row, col)` from `lib.grid`).
  - `def tree_positions(text: str) -> Trees` — `grid(text)` from `lib.grid`, then
    `frozenset(grid_find(cells, TREE))`.
  - `def rows_of(trees: Trees) -> dict[int, tuple[int, ...]]` — row → sorted tuple of tree columns.
  - `def squares_with_top_edge(trees: Trees, row: int, cols: Sequence[int]) -> int` — count squares whose top
    edge lies in `row`.
  - `def count_squares(trees: Trees) -> int` — sum of `squares_with_top_edge` over `rows_of(trees)`.

## Part 1
- Problem in one sentence: the input is a grid of `#` (tree) and `.` (ground); count axis-aligned squares
  (side ≥ 1, sides parallel to the grid) whose four corners are all trees. Interior/edges don't matter.
  A full 5×5 grid of `#` has 16+9+4+1 = 30 squares (confirms axis-aligned only, no tilted squares).
- Input size (from peek): 141×141 grid, 1316 trees (~9.3 per row), charset `#.` only.
- Parse format → types: `type Puzzle = Trees` (frozenset of `(row, col)` of every `#`);
  `parse(text) = tree_positions(text)`. Lines are uniform width; use `lib.grid.grid`.
- Target complexity / est. ops: O(Σ_rows k²) with k trees per row ≈ 141 · 43 pairs ≈ 6e3 set lookups. Trivial.
- Algorithm:
  1. `parse` → `tree_positions(text)`.
  2. `rows_of(trees)`: group columns by row, each sorted ascending.
  3. `squares_with_top_edge(trees, row, cols)`: for every pair `left < right` from `itertools.combinations(cols, 2)`,
     `side = right - left`; count it when `(row + side, left) in trees and (row + side, right) in trees`.
     Return the count (use `sum(1 for ... if ...)`, no mutation).
  4. `count_squares(trees) = sum(squares_with_top_edge(trees, row, cols) for row, cols in rows_of(trees).items())`.
  5. `part1(puzzle) = count_squares(puzzle)`.
- Worked check (example3):
  ```
  #.###
  .##.#
  ##.##
  .#.#.
  .##.#
  ```
  only square: corners (1,1),(1,4),(4,1),(4,4) → 1.
- Examples (p1): ex1 `#.#.#`/3×3 lattice = 5, ex2 full 5×5 = 30, ex3 = 1, ex4 (7×7, two size-4 squares) = 2,
  ex5 = 2 (two unit squares). p2 all `null`.
- Edge cases / traps: each square is counted exactly once (by its top-left/top-right pair); bottom row lookups past
  the grid just miss the set (no bounds check needed); a row with < 2 trees contributes 0; no tilted squares;
  `part2` raises `NotImplementedError` until planned.

## Part 2
- Problem in one sentence: same tree set; now count squares at ANY rotation (corners on integer lattice points,
  side vector `(dr, dc)` arbitrary non-zero, the other side is that vector turned 90°). Axis-aligned squares are
  included (they are the `dc == 0` / `dr == 0` case). Full 7×7 `#` grid = 196, full 5×5 = 50.
- What scaled up (×?): the square shape (any side vector instead of horizontal only); input unchanged (1316 trees).
- Naive cost: all 4-tuples of trees ≈ 1316⁴/24 ≈ 1.25e11 → impossible.
- Escape route: two corners fix the square. Every unordered pair of trees is an edge; the other two corners are
  determined (one square on each side), so check them in the set. Each square has 4 edges → divide by 4.
- Target complexity / est. ops: O(n²) with n = 1316 → 865k pairs × 2 sides ≈ 1.7e6 set lookups (< 1 s).
- File structure changes:
  - New `solution/rotated.py` (test first in `solution/test_rotated.py`), imports `Trees` from `squares.py`:
    - `type Offset = tuple[int, int]`
    - `def quarter_turn(offset: Offset) -> Offset` — `(dr, dc) -> (dc, -dr)`.
    - `def squares_on_edge(trees: Trees, first: Point, second: Point) -> int` — 0, 1 or 2: number of the two
      squares having `first`–`second` as a side whose other two corners are both trees.
    - `def count_rotated_squares(trees: Trees) -> int` — `sum(squares_on_edge(...) for pairs) // EDGES_PER_SQUARE`.
    - `def count_by_corner_and_side(trees: Trees) -> int` — brute reference (below).
  - `constants.py`: add `EDGES_PER_SQUARE: Final = 4` and `GEN_MIN_SIZE: Final = 3`, `GEN_MAX_SIZE: Final = 8`
    (side length range of generated grids).
  - `solve.py`: `part2 = count_rotated_squares(puzzle)`, `brute2 = count_by_corner_and_side(puzzle)`,
    `gen(rng: random.Random) -> str` (thin; may delegate to a `random_map(rng)` helper in `rotated.py` if needed).
- Algorithm (fast):
  1. `ordered = sorted(trees)`; iterate `combinations(ordered, 2)` as `(first, second)`.
  2. `offset = (second[0] - first[0], second[1] - first[1])`; `turn = quarter_turn(offset)`.
  3. For `sign` in `(1, -1)`: side shift `(sign*turn[0], sign*turn[1])`; the square exists when
     `first + shift in trees and second + shift in trees`. `squares_on_edge` returns how many of the 2 sides hit.
  4. Total over all pairs, then `// EDGES_PER_SQUARE` (each square is found once per each of its 4 edges, always on
     the correct side, never twice for the same edge). No bounds checks: off-grid points just miss the set.
- brute2 `count_by_corner_and_side(trees)` (independent method, for `--diff` only):
  1. `max_row`/`max_col` = max coordinates in `trees` (0 if empty → return 0 for empty set).
  2. For every tree `corner`, every `dr in range(1, max_row + max_col + 1)`, `dc in range(0, max_row + max_col + 1)`:
     `v = (dr, dc)`, `w = quarter_turn(v)`; count when `corner+v`, `corner+v+w`, `corner+w` are all in `trees`.
  3. Each square is counted exactly once: walking its corners in cyclic order uses side vectors v, rot v, rot² v,
     rot³ v; exactly one of these four has `dr ≥ 1, dc ≥ 0`. Only for small grids (O(n·R²)).
  - `gen(rng)`: size `rng.randint(GEN_MIN_SIZE, GEN_MAX_SIZE)` square grid, each cell `#` with probability 1/2,
    rows joined by `"\n"` with trailing newline. Use `TREE` and a `GROUND: Final = "."` constant.
- Hand-checked examples (p2): ex1 lattice = 6 (5 axis + diamond), ex2 full 5×5 = 50 (Σ s·(5−s)²),
  ex3 = 5 (given), ex4 = 4 (2 axis + diamonds (2,2),(0,4),(2,6),(4,4) and (2,2),(4,4),(6,2),(4,0)),
  ex5 = 3 (2 unit + (0,1),(1,4),(4,3),(3,0) with side (1,3)), ex6 full 7×7 = 196 (given), ex7 = 6 (given).
- Edge cases / traps: integer `//4` must be exact (assert-free; the sum is always divisible by 4); do not dedupe
  squares via sets of corners (unnecessary and slower); part1 stays axis-only and unchanged.
- Verification: `uv run advent-of-code-check 3 --examples` (all 7 examples, p1 + p2) · `uv run advent-of-code-check 3 --diff` vs brute2:
  yes · scale: none (no size/steps parameter; 1.7e6 ops).

## Test plan
All files in `days/day03/tests/`, each with `pytestmark = pytest.mark.<kind>`; test constants are `Final` module
constants (no magic numbers repeated). Literal grids below are written with `\n` line ends, trailing newline included.
Shared literals used by several kinds (define per file, do not import across test files):
- `LATTICE = "#.#.#\n.....\n#.#.#\n.....\n#.#.#\n"` (example1 content; 9 trees, p1 5, p2 6)
- `FULL_2 = "##\n##\n"`, `FULL_3 = "###\n###\n###\n"`, `DIAMOND = ".#.\n#.#\n.#.\n"`, `ELL = "##\n#.\n"`
- `FULL_3_TREES = frozenset((row, col) for row in range(3) for col in range(3))`,
  `DIAMOND_TREES = frozenset({(0, 1), (1, 0), (1, 2), (2, 1)})`, `ELL_TREES = frozenset({(0, 0), (0, 1), (1, 0)})`

### smoke — `tests/test_smoke.py` (2 cases)
1. `from days.day03.solution import solve, squares, rotated, constants` succeeds; `solve.parse`, `part1`, `part2`,
   `brute2`, `gen` are callable.
2. `solve.parse(LATTICE)` is a `frozenset` of length 9, every element a `tuple` of two `int`s, and contains
   `(0, 0)`, `(2, 4)`, `(4, 2)`.

### unit — `tests/test_unit.py` (21 cases, literal inputs only)
`squares.py`:
1. `tree_positions("#.\n.#\n") == frozenset({(0, 0), (1, 1)})`.
2. `tree_positions("..\n..\n") == frozenset()`.
3. `tree_positions("") == frozenset()` (empty text: `lines` gives `[""]`, no crash).
4. `rows_of(frozenset({(2, 3), (0, 4), (0, 1), (2, 0)})) == {0: (1, 4), 2: (0, 3)}` (columns sorted ascending).
5. `rows_of(frozenset()) == {}`.
6. `squares_with_top_edge(FULL_3_TREES, 0, (0, 1, 2)) == 3` (top edges (0,1), (1,2) side 1 and (0,2) side 2).
7. `squares_with_top_edge(FULL_3_TREES, 2, (0, 1, 2)) == 0` (bottom corners fall off the grid; missing lookups).
8. `squares_with_top_edge(FULL_3_TREES, 0, (1,)) == 0` (row with < 2 trees).
9. `count_squares(frozenset()) == 0`.
10. `count_squares(FULL_3_TREES) == 5`; `count_squares(DIAMOND_TREES) == 0`.
`rotated.py`:
11. `quarter_turn((1, 0)) == (0, -1)`; `quarter_turn((2, 3)) == (3, -2)`; `quarter_turn((0, 0)) == (0, 0)`.
12. `squares_on_edge(FULL_3_TREES, (1, 0), (1, 1)) == 2` (squares on both sides).
13. `squares_on_edge(FULL_3_TREES, (0, 0), (0, 1)) == 1` (only the side inside the grid).
14. `squares_on_edge(ELL_TREES, (0, 0), (0, 1)) == 0` — **only case covering `_has_far_side`'s final `False`**
    (first shifted corner `(1, 0)` is a tree, second `(1, 1)` is not) and its early `return False` (other side).
15. `squares_on_edge(DIAMOND_TREES, (0, 1), (1, 2)) == 1` (tilted side vector (1, 1)).
16. `count_rotated_squares(frozenset()) == 0`.
17. `count_rotated_squares(DIAMOND_TREES) == 1`; `count_rotated_squares(FULL_3_TREES) == 6`.
18. `count_by_corner_and_side(frozenset()) == 0` — **only case covering the `if not trees` branch**.
19. `count_by_corner_and_side(DIAMOND_TREES) == 1`; `count_by_corner_and_side(FULL_3_TREES) == 6`.
20. `random_map(random.Random(seed))` for seeds 0..4: text ends with `"\n"`; `lines = text.splitlines()`;
    `GEN_MIN_SIZE <= len(lines) <= GEN_MAX_SIZE`; every line has length `len(lines)`; `set(text) <= {TREE, GROUND, "\n"}`.
21. `random_map(random.Random(7)) == random_map(random.Random(7))` (deterministic for a seed).

### functional — `tests/test_functional.py` (7 cases, `parse` → `part1` / `part2` / `brute2`, by hand)
1. `"#\n"` → p1 `0`, p2 `0`.
2. `"...\n...\n"` → p1 `0`, p2 `0`.
3. `FULL_2` → p1 `1`, p2 `1`.
4. `DIAMOND` → p1 `0`, p2 `1` (only a tilted square).
5. `FULL_3` → p1 `5` (4 unit + 1 of side 2), p2 `6` (+ the diamond); `brute2` also `6`.
6. `ELL` → p1 `0`, p2 `0`.
7. `solve.gen(random.Random(1))` returns a `str` that `parse` accepts; `part2` of it equals `brute2` of it
   (covers `solve.gen` / `solve.brute2` wiring).

### acceptance — `tests/test_acceptance.py` (2 parametrised tests × 7 examples)
- `@pytest.mark.parametrize("name", [f"example{n}.txt" for n in range(1, 8)])`, `part` in `(1, 2)`:
  `puzzle = solve.parse(day_files.text(name))`; `expected = day_files.answers()[name][f"p{part}"]`;
  `str(solve.partN(puzzle)) == str(expected)`. Expected values come only from `answers.json`, never copied.

### property — `tests/test_property.py` (7 properties, `max_examples=50` each)
Strategy `tree_sets = st.frozensets(st.tuples(st.integers(0, 5), st.integers(0, 5)), max_size=20)`.
1. Agreement with brute force: `count_rotated_squares(trees) == count_by_corner_and_side(trees)`.
2. Axis squares are a subset: `count_rotated_squares(trees) >= count_squares(trees)`.
3. Translation invariance: shifting every point by `(d_row, d_col)` from `st.integers(0, 10)` each leaves both
   `count_squares` and `count_rotated_squares` unchanged.
4. Transpose invariance: `{(col, row) for row, col in trees}` gives the same `count_squares` and
   `count_rotated_squares`.
5. Monotonicity: adding a point `st.tuples(st.integers(0, 5), st.integers(0, 5))` never decreases either count.
6. Rotation identity: `quarter_turn` applied 4 times returns the input; applied twice gives `(-d_row, -d_col)`;
   strategy `st.tuples(st.integers(-100, 100), st.integers(-100, 100))`.
7. Render round trip: for non-empty `tree_sets` (`min_size=1`), render a `(max_row+1)×(max_col+1)` grid with
   `TREE`/`GROUND`, lines joined by `"\n"` + trailing `"\n"`; `solve.parse(rendered) == trees`.

### fuzz — `tests/test_fuzz.py` (2 cases, `max_examples=50`)
`parse` is total: it documents **no exception** (any character that is not `#` is ground; empty text is an empty
map). So the invariant is "never raises, always returns the planned type".
1. `st.text(max_size=40)`: `solve.parse(text)` returns a `frozenset` of `(int, int)` tuples with non-negative
   coordinates, equal to `{(row, col) for row, line in enumerate(text.strip("\n").split("\n")) for col, char in
   enumerate(line) if char == TREE}`.
2. `st.text(alphabet="#.\n", max_size=40)`: `part1` and `part2` of the parsed map return `int`s `>= 0` and
   `part2 >= part1`.

### regression — `tests/test_regression.py` (2 cases)
No rejected answers in `attempts.json` (both parts accepted first try), so only accepted-answer guards:
- For `part` in `(1, 2)`: `str(solve.partN(solve.parse(day_files.text("input.txt")))) ==
  str(day_files.answers()["input.txt"][f"p{part}"])` (skips on CI when the private file is absent).

### performance — `tests/test_performance.py` (1 case)
- `part2` on `day_files.text("input.txt")` finishes in under `10` seconds measured with `time.perf_counter`
  (plan target < 1 s, measured 0.58 s; headroom for runtime type checks). Part 1 is 0.00 s: no case.

### contract — none (the solution declares no pre/post-conditions).
### component — not applicable: rotated.py and squares.py are pinned by their unit tests and solve.py only wires them, which the functional tests cover.

### Coverage map
- `solve.py`: smoke 1–2, functional 1–7 (`gen`/`brute2` only via functional 5 and 7).
- `squares.py`: all lines via unit 1–10; `_has_bottom_edge` true/false via unit 6/7.
- `rotated.py`: `_has_far_side` both `False` exits via unit 14 only (property 1 also likely hits them);
  `count_by_corner_and_side` empty branch via unit 18 only; `random_map` / `_random_row` via unit 20–21 and
  functional 7; `_downward_sides`, `_has_corners` via unit 19 and property 1.
