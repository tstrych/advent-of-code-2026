# Day 06 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Puzzle in one paragraph
Each input line is `ID-ID,ID,...`: light `ID` is wired to every listed light. Wires are undirected
(`1-2` == `2-1`); a wire may be listed from either end only. The whole graph is a square `n × n`
grid graph (each light wired to its orthogonal neighbours), scrambled. Part 1: return the ID of the
light exactly in the middle of the grid (n is odd).

Example (`input/example1.txt`, answer `6`):
```
4--9--2
|  |  |
1--6--5
|  |  |
3--8--7
```

## Vocabulary
- `light`: one numbered node of the panel (`Light`).
- `wire`: an undirected link between two lights (`Wire`, `grid_wires`); not: edge, link.
- `wiring`: every light with the lights it is wired to (`Wiring`, `parse_wiring`).
- `corner`: a light with exactly two wires (`find_corners`, `CORNER_DEGREE`).
- `distance`: the number of wires on a shortest path between two lights (`distances_from`).
- `side_span`: the distance from one corner to an adjacent corner, side length − 1; not: edge.
- `cell`: a (row, col) position in the unscrambled grid (`Cell`); not: point.
- `layout`: the cell of every light (`Layout`, `layout_from`, `grid_layout`).
- `point`: an (x, y) coordinate in the anchors' frame (`Point`, `format_point`); not: cell.
- `anchor`: a light whose point is given (`Placement.anchors`).
- `query`: the light whose point is asked (`Placement.query`, `shifted_query`).
- `mark`: the text after `@` on a placement line, a point or `?` (`mark_line`, `QUERY_MARK`).
- `manual`: the parsed puzzle input, wiring plus placement (`Manual`); its text lines are `wire_lines` and
  `mark_lines`.
- `orientation`: one of the 8 rotations or flips of the grid (`Orientation`, `orientations`).
- `shift`: the translation added after orienting (`Move.shift`, `shifted_query`, `shifted_queries`,
  `MAX_SHIFT`); not: translate.

## File structure
- `solution/wiring.py`: parsing the manual into an undirected adjacency map.
  - `type Light = int`, `type Wiring = Mapping[Light, frozenset[Light]]`
  - `parse_wiring(text: str) -> Wiring`
- `solution/panel/distances.py`: wire distances, corners and centre of a `Wiring`.
  - `distances_from(wiring: Wiring, start: Light) -> dict[Light, int]` (BFS; use `lib.search.bfs` if its
    signature fits, otherwise a plain deque BFS here)
  - `find_corners(wiring: Wiring) -> tuple[Light, ...]` (lights with exactly 2 neighbours, sorted)
  - `centre_light(wiring: Wiring) -> Light`
- `solution/solve.py`: `parse(text) -> Wiring` = `parse_wiring`; `part1(wiring) -> Answer` = `centre_light`;
  `part2` raises `NotImplementedError`. Plus `brute1` and `gen` (below).
- `solution/constants.py`: `CORNER_DEGREE = 2`, `CORNER_COUNT = 4`, `LINE_SEPARATOR = "-"`,
  `LIST_SEPARATOR = ","`.
- Tests (written first): `solution/test_wiring.py`, `solution/test_distances.py`.

## Part 1
- Input size (from peek/explore): 1574 lines, 1681 lights (= 41²), 3280 wires (= 2·41·40), ids 1..2026
  (not contiguous), degree histogram {2: 4, 3: 156, 4: 1521}; no self-loops, no duplicate heads.
  Not every light appears as a line head (1574 < 1681) → lights only appearing on the right side must
  still be nodes. Text ends with a trailing newline.
- Parse format → types: for each non-empty line (`lib.parsing.lines`), split once on `-` into head and
  tail; tail split on `,`; each pair (head, target) adds target to head's set AND head to target's set.
  Build with a local `defaultdict(set)`, return `{light: frozenset(neighbours) ...}` (a new dict, no
  shared mutable state). Raise `ValueError(f"malformed line {line!r}, expected 'ID-ID,ID...'")` if no `-`.
- Target complexity / est. ops: 4 BFS passes, O(V + E) each ≈ 4 · 5e3 = 2e4 ops. Instant.
- Algorithm:
  1. `parse_wiring` builds the undirected adjacency.
  2. `find_corners` returns the lights of degree `CORNER_DEGREE`. If the count is not `CORNER_COUNT`
     raise `ValueError` naming the count found (handles n == 1 / malformed input explicitly).
  3. `centre_light`: compute `corner_distances = [distances_from(wiring, corner) for corner in corners]`.
     `diagonal_span = max(corner_distances[0].values())` (corner to opposite corner = `2(n-1)`);
     `target = diagonal_span // 2` (= `n-1`). Collect every light with
     `all(distances[light] == target for distances in corner_distances)`.
  4. Exactly one such light must exist; return it. Otherwise raise `ValueError` with the candidate list
     (even n has no single middle).
  - Check on example: corners 4, 2, 3, 7; from 4 the max distance is 4 (to 7) → target 2; light 6 is at
    distance 2 from all four corners; 9/1/5/8 are not (e.g. 9 is 1 from 4, 3 from 3). Answer 6.
- Edge cases / traps: ids not contiguous (use dict, never list indexing); wires given from one side only;
  trailing newline; light numbers on the right that never head a line.
- `brute1(wiring) -> Answer`: graph centre by definition — for every light compute eccentricity
  (max BFS distance) with `distances_from`; return the light with the minimum eccentricity (unique for
  odd n). O(V·(V+E)), fine for tiny inputs.
- `gen(rng: random.Random) -> str`: pick odd `n` in {3, 5, 7}; build the n×n grid with labels from
  `rng.sample(range(1, 10 * n * n), n * n)`; collect each undirected wire once, randomly orient it
  (which end is the head), group by head, shuffle the order of lines and of the targets within each line,
  emit `head-t1,t2,...` lines joined by `\n` with a trailing newline.
- Verification: `advent-of-code-check 6 --examples` (expects 6) → `advent-of-code-check 6 --diff` → `advent-of-code-check 6`.

## Part 2
Puzzle: lay the grid out on integer coordinates (adjacent lights 1 apart, any rotation/flip allowed)
so that three **anchor** lights land on given coordinates; answer the coordinates of a **query** light
as the string `"x,y"`. Real input: anchors `1 → (47,30)`, `2 → (29,59)`, `3 → (56,35)`, query `2026`.
The example uses different anchors and query (`1 → (11,20)`, `2 → (10,22)`, `3 → (12,20)`, query `7`,
answer `"12,22"`), and the runner passes no per-file arguments, so the example's anchors live in the
input file: `input/example2.txt` = the example wiring, a blank line, then a second block of lines
`ID@x,y` (anchors) and exactly one `ID@?` (query). Real input / example1 have no second block → use
the constants. Example2 also expects p1 = 6.

- What scaled up (×?): nothing; same 1681-light graph.
- Naive cost: 2 BFS (O(V+E) ≈ 5e3) + 8 orientation tries. Instant.
- Escape route: grid geometry from BFS distances to two adjacent corners, then try the 8 dihedral
  orientations + translation fixed by anchor 1.
- Target complexity / est. ops: O(V + E) ≈ 1e4.
- File structure changes:
  - `solution/constants.py` add: `ANCHOR_SEPARATOR = "@"`, `QUERY_MARK = "?"`,
    `DEFAULT_ANCHORS: tuple[tuple[int, tuple[int, int]], ...] = ((1, (47, 30)), (2, (29, 59)), (3, (56, 35)))`,
    `DEFAULT_QUERY = 2026`.
  - `solution/placement.py` (new): parsing the optional second block.
    - `type Point = tuple[int, int]`
    - `@dataclass(frozen=True) class Placement: anchors: tuple[tuple[Light, Point], ...]; query: Light`
    - `default_placement() -> Placement` (from constants)
    - `parse_placement(block: str) -> Placement`: each line split once on `@`; right side `?` → query,
      else `x,y` → anchor. Raise `ValueError` naming the line if no `@`, and naming the block if the query
      count is not exactly 1 or anchor count is not 3.
  - `solution/orientation.py` (new): geometry.
    - `type Cell = tuple[int, int]` (row, col), `type Layout = Mapping[Light, Cell]`
    - `grid_layout(wiring: Wiring) -> Layout`
    - `orientations() -> tuple[Callable[[Cell], Point], ...]` (or a frozen dataclass `Orientation(swap: bool,
      sign_x: int, sign_y: int)` with `apply(cell) -> Point`; prefer the dataclass)
    - `place(layout: Layout, placement: Placement) -> Point`
  - `solution/solve.py`: `type Puzzle = Manual` where `@dataclass(frozen=True) class Manual: wiring: Wiring;
    placement: Placement` (define `Manual` in `placement.py`). `parse`: `parts = blocks(text)`;
    wiring = `parse_wiring(parts[0])`; placement = `parse_placement(parts[1])` if `len(parts) > 1` else
    `default_placement()`; more than 2 blocks → `ValueError`. `part1` / `brute1` use `puzzle.wiring`.
    `part2` → `format_point(place(grid_layout(puzzle.wiring), puzzle.placement))` with
    `format_point((x, y)) = f"{x}{LIST_SEPARATOR}{y}"`.
  - Tests first: `solution/test_placement.py`, `solution/test_orientation.py`.
- Algorithm:
  1. `grid_layout`: `corners = find_corners(wiring)`; `origin = corners[0]`;
     `from_origin = distances_from(wiring, origin)`; `side_span = max(from_origin.values()) // 2` (= side − 1);
     `neighbour_corner = min(c for c in corners if from_origin[c] == side_span)`;
     `from_neighbour = distances_from(wiring, neighbour_corner)`. For each light with `a = from_origin[l]`,
     `b = from_neighbour[l]`: `row = (a + b - side_span) // 2`, `col = (a - b + side_span) // 2`.
     (Origin at (0,0), neighbour corner at (0, side_span); row+col = a, row+(side_span−col) = b.)
  2. `Orientation(swap, sign_x, sign_y).apply((row, col))`: `(u, v) = (col, row) if swap else (row, col)`;
     return `(sign_x * u, sign_y * v)`. All 8 = product of swap ∈ {False, True}, signs ∈ {1, −1}².
  3. `place`: first anchor `(light0, target0)`; for each orientation: `base = apply(layout[light0])`,
     `shift = target0 − base`; the orientation fits if for every anchor `apply(layout[light]) + shift ==
     target`. Exactly one orientation must fit (non-collinear anchors), else `ValueError` naming the number
     of fits and the anchors. Return `apply(layout[query]) + shift`. Missing anchor/query light →
     `KeyError` is fine but prefer `ValueError(f"light {light} not in the grid")`.
  - Example check: origin = 2, side_span = 2, neighbour corner = 4 → 2 at (0,0), 4 at (0,2), 9 (0,1),
    1 (1,2), 3 (2,2), 7 (2,0). Only swap=False, sign_x=+1, sign_y=−1 fits: 1 → (1,−2), shift =
    (11,20) − (1,−2) = (10,22); 2 → (0,0)+shift = (10,22) ✓; 3 → (2,−2)+shift = (12,20) ✓;
    7 → (2,0)+shift = (12,22) → `"12,22"`.
- Edge cases: anchors collinear → more than one fit → raise; query absent → raise; ids not contiguous.
- `brute2(puzzle) -> Answer`: independent derivation — instead of one layout × 8 orientations, build
  8 layouts (each corner as origin × each of its two neighbour corners, via the step-1 formula with that
  pair) and map each with the identity orientation plus the shift from anchor 1; keep layouts where all
  anchors match; require all matching layouts to give the same query point; return it formatted.
  (Factor the step-1 formula as `layout_from(wiring, origin, neighbour_corner) -> Layout` in
  `orientation.py` so both use it; `grid_layout` calls it with the chosen pair.)
- `gen(rng)` (extend part 1's): labels = `[1, 2, 3, DEFAULT_QUERY]` + `rng.sample` of other ids from
  `range(4, 10 * side * side)` excluding `DEFAULT_QUERY`, total `side²`, then shuffle. Pick a random
  orientation (rng choices of swap/signs) and shift (`rng.randint(-50, 50)` twice); anchors 1,2,3 =
  oriented row-major grid cells + shift. If the three anchor cells are collinear (same row, same col, or
  cross product of the two difference vectors == 0), reshuffle labels and retry. Emit the part-1 wiring
  lines, a blank line, `1@x,y`, `2@x,y`, `3@x,y`, `{DEFAULT_QUERY}@?`, trailing newline. Part 1's
  `--diff` keeps working since `parse` handles the block.
- Verification: `advent-of-code-check 6 --examples` (ex2.p2 = `12,22`, ex1/ex2 p1 = 6) → `advent-of-code-check 6 --diff`
  → `advent-of-code-check 6`. No size parameter → no `advent-of-code-measure-scaling`.

## Test plan
Shared literals (put them in each test module that needs them, or in `tests/grids.py`; no puzzle files
except in smoke):
- `SQUARE` = the 3×3 grid labelled row-major `1 2 3 / 4 5 6 / 7 8 9`, every wire listed once, 5 lines
  (2, 4, 6, 8 never head a line): `"5-2,4,6,8\n1-2,4\n3-2,6\n7-4,8\n9-6,8\n"`.
- `SQUARE_WIRING` = `{1: {2,4}, 2: {1,3,5}, 3: {2,6}, 4: {1,5,7}, 5: {2,4,6,8}, 6: {3,5,9}, 7: {4,8},
  8: {5,7,9}, 9: {6,8}}` (values as `frozenset`).
- `SQUARE_CELLS` = `{1: (0,0), 2: (0,1), 3: (0,2), 4: (1,0), 5: (1,1), 6: (1,2), 7: (2,0), 8: (2,1), 9: (2,2)}`.
- `PATH` = `"1-2\n2-3\n"` (degrees 1, 2, 1: exactly 1 light of `CORNER_DEGREE`, the middle light 2), `RING` = `"1-2,3\n4-2,3\n"` (2×2 grid: 4 corners, no centre).
- `IDENTITY = Orientation(swap=False, sign_x=1, sign_y=1)`.

### smoke — `tests/test_smoke.py`
1. `day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})` runs every example
   with an expected answer (ex1.p1, ex2.p1, ex2.p2) end to end; assert the returned time is `< 1.0`.

### unit — `tests/test_unit.py`
wiring:
1. `parse_line("5-2,4")` → `(5, [2, 4])`.
2. `parse_line("12")` → `ValueError` matching `"malformed line '12'"` (the only `if not separator` hit
   besides fuzz).
3. `parse_wiring("1-2,3\n")` → `{1: frozenset({2,3}), 2: frozenset({1}), 3: frozenset({1})}`.
4. `parse_wiring("1-2\n2-1\n")` → `{1: frozenset({2}), 2: frozenset({1})}` (wire listed from both ends).
5. `parse_wiring(SQUARE)` → `SQUARE_WIRING` (targets that never head a line are still nodes).
layout:
6. `distances_from(parse_wiring(PATH), 1)` → `{1: 0, 2: 1, 3: 2}`.
7. `distances_from({1: frozenset({2}), 2: frozenset({1}), 3: frozenset({4}), 4: frozenset({3})}, 1)` →
   `{1: 0, 2: 1}` (other component unreachable).
8. `is_corner(SQUARE_WIRING)(1)` → `True`; `is_corner(SQUARE_WIRING)(5)` → `False`.
9. `find_corners(SQUARE_WIRING)` → `(1, 3, 7, 9)`.
10. `find_corners(parse_wiring(PATH))` → `ValueError` matching `"found 1 corners, expected 4"` (only light 2 has degree 2).
11. `centre_light(SQUARE_WIRING)` → `5`.
12. `centre_light(parse_wiring(RING))` → `ValueError` matching `"expected exactly one centre light, found \[\]"`
    (only case for the `len(candidates) != 1` branch).
placement:
13. `default_placement()` → `Placement(anchors=((1, (47, 30)), (2, (29, 59)), (3, (56, 35))), query=2026)`.
14. `split_mark("7@?")` → `(7, "?")`; `split_mark("7@11,20")` → `(7, "11,20")`.
15. `split_mark("7")` → `ValueError` matching `"malformed line '7'"`.
16. `parse_point("11,20")` → `(11, 20)`; `parse_point("-3,4")` → `(-3, 4)`.
17. `parse_point("1,2,3")` → `ValueError` (too many values to unpack).
18. `format_point((12, 22))` → `"12,22"`; `format_point((-1, 0))` → `"-1,0"`.
19. `parse_placement("1@11,20\n2@10,22\n3@12,20\n7@?\n")` →
    `Placement(anchors=((1, (11, 20)), (2, (10, 22)), (3, (12, 20))), query=7)`.
20. `parse_placement("1@0,0\n2@0,1\n3@1,0\n7@?\n8@?")` → `ValueError` matching `"bad block"` (two queries).
21. `parse_placement("1@0,0\n2@0,1\n7@?")` → `ValueError` matching `"expected 3 anchors and 1 query"`.
orientation:
22. `IDENTITY.apply((2, 3))` → `(2, 3)`; `Orientation(True, -1, 1).apply((2, 3))` → `(-3, 2)`;
    `Orientation(False, 1, -1).apply((2, 3))` → `(2, -3)`.
23. `Move(Orientation(False, 1, -1), (10, 22)).apply((1, 2))` → `(11, 20)`.
24. `orientations()` has 8 elements, all distinct; `{o.apply((1, 2)) for o in orientations()}` has 8 points.
25. `cell_between(2, 0, 2)` → `(0, 2)`; `cell_between(2, 4, 2)` → `(2, 0)`; `cell_between(4, 2, 2)` → `(2, 2)`;
    `cell_between(0, 2, 2)` → `(0, 0)`.
26. `layout_from(SQUARE_WIRING, 1, 3)` → `SQUARE_CELLS`.
27. `layout_from(SQUARE_WIRING, 1, 7)` → `SQUARE_CELLS` transposed (`{light: (col, row)}`), e.g. 3 → (2, 0).
28. `neighbour_corners(SQUARE_WIRING, 1)` → `(3, 7)`; `neighbour_corners(SQUARE_WIRING, 9)` → `(3, 7)`.
29. `grid_layout(SQUARE_WIRING)` → `SQUARE_CELLS`.
30. `cell_of(SQUARE_CELLS, 5)` → `(1, 1)`; `cell_of(SQUARE_CELLS, 42)` → `ValueError` matching
    `"light 42 not in the grid"`.
31. `move_onto(SQUARE_CELLS, (1, (10, 20)), IDENTITY)` → `Move(IDENTITY, (10, 20))`.
32. `shifted_query(SQUARE_CELLS, Placement(((1, (10, 20)), (3, (10, 22)), (7, (12, 20))), 9), IDENTITY)` →
    `((12, 22),)`; same placement with `Orientation(True, 1, 1)` → `()` (the early `return ()` branch).
33. `place(SQUARE_CELLS, Placement(((1, (0, 0)), (3, (2, 0)), (7, (0, 2))), 9))` → `(2, 2)` (swap fits).
34. `place(SQUARE_CELLS, Placement(((1, (0, 0)), (2, (0, 1)), (3, (0, 2))), 9))` → `ValueError` matching
    `"2 orientations fit"` (collinear anchors; only case for that branch).
generator:
35. `grid_wires([1, 2, 3, 4], 2)` → `[(1, 2), (1, 3), (2, 4), (3, 4)]`; `len(grid_wires(list(range(1, 10)), 3))` → 12.
36. `group_by_head(random.Random(0), grid_wires(list(range(1, 10)), 3))`: the set of
    `frozenset({head, target})` over all (head, targets) pairs equals the set of `frozenset(wire)`, and the
    total number of targets is 12.
37. `format_line(5, [2, 4])` → `"5-2,4"`; `mark_line(7, "?")` → `"7@?"`.
38. `parse_wiring("\n".join(wiring_lines(random.Random(1), list(range(1, 10)), 3)))` → `SQUARE_WIRING`.
39. `offset_from((1, 1), (3, 0))` → `(2, -1)`.
40. `collinear((0, 0), (1, 1), (2, 2))` → `True`; `collinear((0, 0), (0, 1), (1, 0))` → `False`.
41. `anchor_cells([9, 1, 2, 3, 4, 5, 6, 7, 8], 3)` → `[(0, 1), (0, 2), (1, 0)]`.
42. `random_labels(random.Random(seed), 3)` for every seed in `range(20)`: length 9, distinct, contains
    1, 2, 3 and 2026, anchor cells not collinear. (Over 20 seeds on side 3 the reshuffle loop body runs;
    if coverage still shows it missed, add a seed found to need a retry.)
43. `random_move(random.Random(seed))` for seeds `range(10)`: orientation in `orientations()`, both shift
    components in `[-50, 50]`.
44. `anchor_lines(random.Random(0), labels, 3)` with `labels = [1, 2, 3, 4, 2026, 5, 6, 7, 8]`: 4 lines,
    the last is `"2026@?"`, the first three start with `"1@"`, `"2@"`, `"3@"`.
solve helpers:
45. `solve.eccentricity(solve.parse(SQUARE), 1)` → `4`; `(…, 5)` → `2`.
46. `solve.brute1(solve.parse(SQUARE))` → `5`.
47. `solve.shifted_queries(puzzle, 1)` with `puzzle = Manual(SQUARE_WIRING,
    Placement(((1, (10, 20)), (3, (10, 22)), (7, (12, 20))), 9))` → `{(12, 22)}`.
48. `solve.brute2(Manual(SQUARE_WIRING, Placement(((1, (0, 0)), (2, (0, 1)), (3, (0, 2))), 9)))` →
    `ValueError` matching `"matching layouts give"` (only case for brute2's error branch).
49. `solve.parse(solve.gen(random.Random(0)))` returns a `Manual` whose wiring has exactly 4 corners.

### functional — `tests/test_functional.py`
1. `part1(parse(SQUARE))` → `5` (default placement is not used by part 1).
2. `part2(parse(SQUARE + "\n1@0,0\n3@2,0\n7@0,2\n9@?\n"))` → `"2,2"` (swap orientation, no shift).
3. `part2(parse(SQUARE + "\n1@10,20\n3@10,22\n7@12,20\n9@?\n"))` → `"12,22"` (identity + shift).
4. `part2(parse(SQUARE + "\n1@0,0\n3@0,-2\n7@-2,0\n5@?\n"))` → `"-1,-1"` (no swap, both signs −1).
5. `part1(parse(PATH))` → `ValueError` matching `"found 1 corners"`.
6. `part1(parse(RING))` → `ValueError` matching `"expected exactly one centre light"`.
7. `part2(parse(SQUARE + "\n1@0,0\n2@0,1\n3@0,2\n9@?\n"))` → `ValueError` (collinear anchors).
8. `part2(parse(SQUARE + "\n1@0,0\n3@2,0\n7@0,2\n42@?\n"))` → `ValueError` matching `"light 42 not in the grid"`.
9. `parse(SQUARE + "\n1@0,0\n3@2,0\n7@0,2\n9@?\n\n1@0,0\n")` → `ValueError` matching
   `"found 1 extra blocks"` (only case for the >2-blocks branch).
10. `parse(SQUARE).placement` → `default_placement()` (one-block branch).

### acceptance — nothing to plan
`answers.json` already holds ex1.p1 = 6, ex2.p1 = 6, ex2.p2 = `"12,22"` — every example the plan uses.

### property — `tests/test_property.py`
1. Differential: `seed = st.integers(0, 2**32 - 1)`, `max_examples=30`; `puzzle = parse(gen(Random(seed)))`;
   `part1(puzzle) == brute1(puzzle)` and `part2(puzzle) == brute2(puzzle)`.
2. Symmetry: same strategy, `max_examples=30`; for every light `a` and `b in wiring[a]`: `a in wiring[b]`,
   and the degree histogram is `{2: 4, 3: 4(n−2), 4: (n−2)²}` with `n = isqrt(len(wiring))`.
3. Line-order independence: `st.permutations(lines(SQUARE))` and, per line, the target order shuffled via
   `st.randoms()`; `max_examples=30`; `parse_wiring(joined) == SQUARE_WIRING` and `part1 == 5`.
4. Point round trip: `st.tuples(st.integers(-10**6, 10**6), st.integers(-10**6, 10**6))`, `max_examples=50`;
   `parse_point(format_point(p)) == p`.
5. Orientation isometry: `st.sampled_from(orientations())` and two cells from
   `st.tuples(st.integers(-100, 100), st.integers(-100, 100))`, `max_examples=50`; the Manhattan distance
   between the applied points equals that between the cells.
6. Layout is a grid: same seed strategy, `max_examples=20`; `grid_layout(puzzle.wiring)` maps lights
   bijectively onto `{0..n−1}²` and every wire joins two cells at Manhattan distance 1.

### fuzz — `tests/test_fuzz.py`
Documented: `parse` raises `ValueError` or returns a `Manual`; nothing else (no `IndexError`/`KeyError`).
1. `st.text(alphabet="0123456789-,@?\n ", max_size=60)`, `max_examples=50`.
2. `st.text(max_size=40)` (any unicode), `max_examples=50`.
3. `st.lists(st.integers(0, 50), min_size=1, max_size=6)` turned into lines `"a-b,c"` style with a random
   number of blank lines between them (`st.integers(0, 3)`), `max_examples=50` (hits the >2-blocks branch
   and the anchor-block parser on wiring-shaped text).

### component — `tests/test_component.py`
`panel/orientation.py` and `panel/generator.py` each combine several functions with real logic.
1. orientation: `grid_layout` → `place` on `SQUARE_WIRING` with every one of the 8 orientations: build the
   anchors 1, 3, 7 by `Move(o, (5, -7)).apply(SQUARE_CELLS[light])` and query 5; `place` returns
   `Move(o, (5, -7)).apply((1, 1))` for each `o`.
2. generator: `random_manual(Random(seed))` for seeds `range(5)`: `blocks` gives 2 blocks; the wiring
   parses to a grid of side in `GRID_SIDES` (4 corners, `len == side²`); the second block parses to a
   `Placement` with anchors on 1, 2, 3 and query 2026; `place(grid_layout(...), placement)` does not raise.

### regression — not applicable: attempts.json has no rejected answers

### performance — not applicable: both parts run in 0.01s, O(V+E), not slow-prone

### contract — `tests/test_contract.py`
Add to `solution/` (predicates as named module-level functions next to the decorated function):
- `panel/wiring.py`: `@deal.post(is_symmetric)` on `parse_wiring`, `is_symmetric(wiring: Wiring) -> bool`
  = every `b in wiring[a]` has `a in wiring[b]`.
- `panel/distances.py`: `@deal.pre(start_is_wired)` on `distances_from`, `start_is_wired(wiring: Wiring,
  start: Light) -> bool` = `start in wiring`.
- `panel/distances.py`: `@deal.ensure(centre_is_wired)` on `centre_light`, `centre_is_wired(wiring: Wiring,
  result: Light) -> bool` = `result in wiring`.
Cases:
1. `part1(parse(SQUARE))` → 5 and `part2` of functional case 3 → `"12,22"` run under all three contracts.
2. Predicates directly: `is_symmetric(SQUARE_WIRING)` True, `is_symmetric({1: frozenset({2}), 2: frozenset()})`
   False; `start_is_wired(SQUARE_WIRING, 1)` True, `(…, 42)` False; `centre_is_wired(SQUARE_WIRING, 5)` True,
   `(…, result=42)` False.
3. `distances_from(SQUARE_WIRING, 42)` → `deal.PreContractError`.
4. Post violation: `deal.post(is_symmetric)(one_way)` where `one_way(text: str) -> Wiring` returns
   `{1: frozenset({2}), 2: frozenset()}`; calling it → `deal.PostContractError`.
5. Ensure violation: `deal.ensure(centre_is_wired)(far_light)` where `far_light(wiring: Wiring) -> Light`
   returns 42; calling it on `SQUARE_WIRING` → `deal.PostContractError`.

### Coverage map (single-case branches)
- `parse` >2 blocks: functional 9 (+ fuzz 3). `parse` one block: functional 1/10.
- `parse_line` / `split_mark` missing separator: unit 2 / 15 (+ fuzz).
- `find_corners` wrong count: unit 10, functional 5. `centre_light` no single centre: unit 12, functional 6.
- `parse_placement` bad counts: unit 20, 21. `cell_of` missing light: unit 30, functional 8.
- `shifted_query` early `()`: unit 32 (and every `place` call). `place` ≠ 1 fit: unit 34, functional 7.
- `brute2` error: unit 48. `random_labels` reshuffle loop: unit 42 (property 1 as backup).
