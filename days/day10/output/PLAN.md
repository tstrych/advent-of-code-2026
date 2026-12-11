# Day 10 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Vocabulary
- `region`: one blank-line-separated grid of the input (type `Region`); not: map, block
- `cell`: a `(row, col)` grid position (`type Cell = tuple[int, int]`); not: point, tile
- `crystal`: a `#` cell, never entered; not: wall
- `path`: a `.` cell (walkable)
- `robot`: a `@` cell, a robot's start (walkable); not: bot, agent
- `shelter`: an `S` cell, the cell a robot must end on (walkable); not: target, goal
- `walkable`: the frozenset of all non-crystal cells of a region
- `move`: one robot stepping one cell up/down/left/right (the puzzle's "instruction"); not: step, instruction
- `distance`: fewest moves between two cells through walkable cells (BFS), ignoring other robots
- `cost`: fewest total moves to put every robot of a region on its own shelter; not: score, total
- `placement`: the frozenset of cells occupied by the robots at one moment (brute force state); not: state, configuration

- `reachable`: a robot–shelter pair whose distance exists (same connected walkable component); unreachable pairs
  are forbidden in the matching, never an error by themselves
- `matching`: a one-to-one choice of a shelter for every robot using reachable pairs only
- `broadcast`: (part 2) one direction sent to every robot of a region at once; each robot makes that move if the
  target cell is walkable, else stays put. Counted as 1 no matter how many robots move; not: instruction, command
- `direction`: index 0..3 into `constants.OFFSETS` (up, down, left, right); not: heading
- `maze`: the connected walkable component of one robot; must hold exactly that robot and exactly one shelter
  (type `Maze`); not: component, area
- `position`: a maze's cell as an int index into that maze's sorted cells; not: spot, node
- `formation`: a tuple of positions, one per maze, in `region.robots` order (part 2 search state); not: placement
  (that is part 1's frozenset of cells), state
- `fewest_broadcasts`: fewest broadcasts taking the start formation to the shelter formation; not: cost
- `bound`: for a group of 1 or 2 mazes, the exact fewest broadcasts from each of the group's formations to the group's
  shelter formation (dict); the max over groups is the A* estimate; not: heuristic, table
- `group`: the 1 or 2 mazes (maze indices) one bound is computed for
- `estimate`: the A* lower bound on the broadcasts left from a formation: the max bound over all groups
  (type `Estimate`)
- `transitions`: per maze and direction, the position every position ends on after that broadcast
- `predecessors`: the inverse of transitions: per maze and direction, the positions a broadcast moves onto a position

## File structure
The lint gate allows at most 8 non-`__init__` modules directly in `solution/` (tests and `explore.py` count). So
the brute force lives in a subpackage; its test stays in `solution/` (ruff/mypy/coverage patterns expect that).
`solution/` then holds exactly 8: `solve.py`, `constants.py`, `region.py`, `matching.py`,
`test_region.py`, `test_matching.py`, `test_brute.py`, `test_broadcast.py` (part 2; `explore.py` was removed).
- `solution/constants.py`: `CRYSTAL = "#"`, `ROBOT = "@"`, `SHELTER = "S"`.
- `solution/region.py`: `type Cell`, `Region` (frozen dataclass: `walkable: frozenset[Cell]`,
  `robots: tuple[Cell, ...]`, `shelters: tuple[Cell, ...]`), `parse_region(text: str) -> Region`,
  `distances_from(walkable: frozenset[Cell], start: Cell) -> dict[Cell, int]` (BFS; only reachable cells are keys).
- `solution/matching.py`: `NoMatchingError(ValueError)`, `region_cost(region: Region) -> int`.
- `solution/reference/__init__.py` (empty docstring module) + `solution/reference/brute.py`:
  `NoPlacementError(ValueError)`, `placement_cost(region: Region) -> int`, `random_region_text(rng: random.Random) -> str`.
  (Move the existing `solution/brute.py` here: `advent-of-code-remove 10 days/day10/solution/brute.py`, then create
  the new file; imports become `from days.day10.solution.reference.brute import ...`.)
- `solution/solve.py`: `type Puzzle = tuple[Region, ...]`; `parse`, `part1`, `brute1`, `gen` wire the above.
- Tests: `solution/test_region.py`, `solution/test_matching.py`, `solution/test_brute.py` (tests the reference package).

## Part 1
- Input size: 5 regions, up to 49×97, 26 robots total; per region robots = shelters: 4, 12, 5, 3, 2; walkable up to
  2302 cells. NOT every robot reaches every shelter: walkable cells split into several components (example region 1:
  51 cells, 48 edges; the real regions likewise), but every region has a finite matching (checked: 56, 104, 72, 168,
  700). Example: 3 regions → 28, 36, 48.
- Parse format: `lib.parsing.blocks(text)` → one string per region; `grid_cells(block)` → `{cell: char}`; walkable =
  cells whose char != `CRYSTAL`; robots / shelters = sorted cells with `ROBOT` / `SHELTER`.
- Key fact: robots are interchangeable (any robot may take any shelter) and moves are sequential, so collisions never
  add moves: when one robot would block another, they swap roles. Hence cost = min-cost perfect matching of robots to
  shelters with BFS distance as weight. Verified on the example (joint placement BFS = 28, 48) and on the real
  regions with ≤3 robots (168, 700 both equal the matching).
- Target complexity: one BFS per robot O(robots·cells) ≈ 26·2300 = 6e4, Hungarian on ≤12×12. Instant.
- Algorithm:
  1. `parse(text)`: `tuple(parse_region(block) for block in blocks(text))`.
  2. `region_cost(region)`: if `len(robots) != len(shelters)` raise `NoMatchingError` with both counts. For each
     robot, `distances_from(region.walkable, robot)`; build a numpy **float** matrix `[robot][shelter]` =
     `float(distance)` when the shelter is a key of that robot's distances, else `math.inf` (forbidden pair, no
     error). Call `rows, cols = scipy.optimize.linear_sum_assignment(matrix)` inside `try`; scipy raises
     `ValueError("cost matrix is infeasible")` when no matching avoids every `inf` → re-raise as
     `NoMatchingError` naming the region's robots and shelters (`raise ... from error`). Return
     `int(matrix[rows, cols].sum())` (finite by then).
  3. `part1(puzzle)`: `math.prod(region_cost(region) for region in puzzle)`.
  4. `brute1(puzzle)`: `math.prod(placement_cost(region) for region in puzzle)`; `placement_cost` is BFS from
     `frozenset(robots)` where a neighbour placement moves one robot to an adjacent walkable cell not in the
     placement; return the move count when placement == `frozenset(shelters)`; raise `NoPlacementError` (robots and
     shelters in the message) when the BFS exhausts. It never looks at reachability itself.
  5. `random_region_text(rng)`: a 5×6 grid bordered by crystals; each interior cell (3×4 = 12) is a crystal with
     probability 0.3, else a path; pick k = 2 or 3; choose 2k distinct non-crystal interior cells (retry the grid if
     fewer than 2k exist), the first k become `ROBOT`, the rest `SHELTER`. Return the rows joined by "\n".
     Separate components and unreachable pairs are allowed and wanted (they are what the real input has).
  6. `gen(rng) -> str`: build 1–2 regions; for each, loop `text = random_region_text(rng)` until
     `placement_cost(parse_region(text))` does not raise `NoPlacementError` (catch exactly that class); join
     regions with "\n\n". Placements ≤ C(12,3) = 220 states, so the loop is instant.
- Edge cases: robots start on paths; shelter cells are walkable and may be passed through;
  robots count == shelters count per region (`NoMatchingError` otherwise); disconnected walkable parts exist, so
  unreachable robot–shelter pairs are normal: `inf` in the matrix, never an exception. Tests must include a region
  with two components (e.g. a crystal column splitting it, one robot + one shelter per side) and a region with no
  matching (both shelters on the other side of a crystal column from one robot) → `NoMatchingError`.
- Verification: `advent-of-code-check 10 --examples` (48384), `advent-of-code-check 10 --diff` (brute1 vs part1).

## Part 2
- Rule: every robot of a region receives every broadcast; it makes the move if the target cell is walkable, else
  stays (robots in shelters move too). Answer per region = fewest broadcasts until every robot is on a shelter at the
  same moment; output = product over regions. Example: 21, 16, 34 → **11424**.
- Input structure (measured with an explore script, now removed): in every region, example and real, each robot
  sits alone in its own maze (a perfect-maze tree: cells − edges = 1), each maze holding exactly one shelter
  (real: robot top-left, shelter bottom-right). Real mazes per region: 4×31 cells, 12×17, 5×31, 3×127, 2×1151.
  So robots never meet (collisions are impossible) and each robot's shelter is forced.
- What scaled up: the joint search state is a formation over all mazes: 17^12 ≈ 6e14 for region 2,
  31^5 ≈ 3e7 for region 3. Naive BFS over formations is far over 1e8 (a capped BFS hit 3e5 states in every region).
- Escape route: A* over formations with an admissible, consistent estimate = max over all groups of 2 mazes of the
  group's exact bound (reverse BFS in the 2-maze product). Measured: A* closes 201, 1689, 366, 1652, 1058
  formations; whole real input ≈ 2 s (dominated by the 1151² ≈ 1.3e6-entry bound of region 5). Example closes 22/48/165.
- Target: bounds Σ pairs n_a·n_b·4 ≈ 5e6 ops + A* a few thousand formations × pairs. < 3 s.
- File structure changes (keep `solution/` at 8 modules; explore.py was removed for room):
  - `constants.py`: add `OFFSETS = ((-1, 0), (1, 0), (0, -1), (0, 1))` (up, down, left, right), `GROUP_SIZE = 2`,
    `MAZE_SIDE = 3` (interior rows/cols of a random maze), `FEWEST_MAZES = 1`, `MOST_MAZES = 3`.
  - New subpackage `solution/broadcast/` (`__init__.py` docstring only):
    - `maze.py`: `MazeShapeError(ValueError)`; `@dataclass(frozen=True) class Maze: transitions:
      tuple[tuple[int, ...], ...]` (`transitions[direction][position]` = position after that broadcast),
      `start: int`, `shelter: int`; `mazes_of(region: Region) -> tuple[Maze, ...]`;
      `predecessors(maze: Maze) -> tuple[tuple[tuple[int, ...], ...], ...]`.
    - `bound.py`: `type Formation = tuple[int, ...]`; `type Bound = dict[Formation, int]`;
      `group_bound(group: tuple[Maze, ...]) -> Bound`; `class Estimate` (frozen dataclass: `groups:
      tuple[tuple[int, ...], ...]` maze indices, `bounds: tuple[Bound, ...]`) with `covers(formation) -> bool` and
      `of(formation) -> int`; `estimate_for(mazes: tuple[Maze, ...]) -> Estimate`.
    - `search.py`: `NoBroadcastError(ValueError)`; `fewest_broadcasts(region: Region) -> int`.
  - `reference/drafting.py`: `random_paths(rng, interior: list[Cell]) -> list[Cell]`,
    `draft_text(cells: dict[Cell, str], height, width) -> str` (unmarked cells are crystals), both used by the two
    random region generators; `constants.PERCENT = 100`. Tested in `test_brute.py`.
  - `reference/broadcast_brute.py`: `NoBroadcastPlacementError(ValueError)`, `broadcast_brute_count(region) -> int`,
    `random_maze_region_text(rng: random.Random) -> str`.
  - `solution/test_broadcast.py`: tests `broadcast/` (maze, bound, search). `test_brute.py` gains brute2 tests.
- Algorithm:
  1. `mazes_of(region)`: for each robot in `region.robots` order: `cells = sorted(distances_from(region.walkable,
     robot))`, `index = {cell: position}`; robots inside = robots in `index`, shelters inside = shelters in `index`;
     if either count != 1 raise `MazeShapeError` naming the robot and both counts. `transitions[d][p]` =
     `index[target]` if `target = cell + OFFSETS[d]` is in `index`, else `p`. `start = index[robot]`,
     `shelter = index[the one shelter]`. Also raise `MazeShapeError` if `len(region.shelters) != len(region.robots)`
     (a shelter in no robot's maze).
  2. `predecessors(maze)[d][p]` = tuple of positions `q` with `transitions[d][q] == p` (a position can have
     several, e.g. itself when blocked).
  3. `group_bound(group)` (1 or 2 mazes): reverse BFS from `shelter_formation = tuple(m.shelter for m in group)` with distance 0;
     for a formation `f` and each direction `d`, its predecessor formations are
     `itertools.product(*(predecessors(m)[d][f[k]] for k, m in enumerate(group)))`; unseen ones get distance + 1.
     Formations never reached are absent (they can never finish). Compute `predecessors` once per maze, not per pop.
  4. `estimate_for(mazes)`: `groups = tuple(itertools.combinations(range(len(mazes)), min(GROUP_SIZE,
     len(mazes))))` (one maze alone → the single group `(0,)`); `bounds` = `group_bound` of each group's mazes.
     `covers(f)` = every group's sub-formation `tuple(f[i] for i in group)` is a key of its bound;
     `of(f)` = max of those bound values. Both are lower bounds on remaining broadcasts and consistent
     (one broadcast changes each exact group distance by at most 1), so A* with closing-on-pop is optimal.
  5. `fewest_broadcasts(region)`: `mazes = mazes_of(region)`; `start = tuple(m.start ...)`, `shelter_formation =
     tuple(m.shelter ...)`; if not `covers(start)` raise `NoBroadcastError` (robots in the message). Heap of
     `(broadcasts_so_far + estimate, broadcasts_so_far, formation)`, dict `broadcasts_so_far`, set `closed`. Pop; skip
     if closed; close; return its broadcasts if formation == shelter_formation. For each direction: `moved = tuple(m.transitions[d][p] for m, p in
     zip(mazes, formation, strict=True))`; skip if not `covers(moved)`; push if `broadcasts + 1 < broadcasts_so_far.get(...)`
     (use `moved not in broadcasts_so_far or ...`, no sentinel). Heap empty → `NoBroadcastError`.
  6. `part2(puzzle)`: `math.prod(fewest_broadcasts(region) for region in puzzle)`.
  7. `broadcast_brute_count(region)` (independent of mazes/bounds): `lib.search.bfs` from `region.robots` (tuple of
     cells); neighbours: for each offset in `OFFSETS`, every robot moves to `cell + offset` if that cell is walkable
     and not occupied by another robot's current cell, else stays (collisions never happen in generated input; the
     check just keeps it rule-faithful); finished when `frozenset(robot_cells) == frozenset(region.shelters)`; not reached
     → `NoBroadcastPlacementError`.
  8. `brute2(puzzle)`: `math.prod(broadcast_brute_count(region) for region in puzzle)`.
  9. `random_maze_region_text(rng)`: k = `randint(FEWEST_MAZES, MOST_MAZES)` mazes side by side; grid height
     `MAZE_SIDE + 2`, width `1 + k * (MAZE_SIDE + 1)`, everything crystal except maze interiors (maze b occupies cols
     `1 + b*(MAZE_SIDE+1)` … `+ MAZE_SIDE - 1`, rows 1…MAZE_SIDE). Per maze, retry until valid: each interior cell is a
     path unless `rng.randrange(100) < CRYSTAL_PERCENT`; need ≥ 2 paths; pick robot, shelter = `rng.sample(paths, 2)`;
     keep only paths reached from the robot (BFS inside the maze), others become crystal; retry if the
     shelter isn't in it. Rows joined by "\n". Brute state space ≤ 9³ = 729.
  10. `gen(rng)`: 1–2 regions of `random_maze_region_text`, joined by "\n\n" (no retry loop needed: every robot
      reaches its shelter alone, but the joint broadcast may still be impossible — then catch
      `NoBroadcastPlacementError` and regenerate that region, like part 1's `_solvable_region_text`). Maze regions
      are valid part 1 input too, so `--diff` checks both parts. `random_region_text` stays for part 1's tests.
- Edge cases: a robot already on its shelter (estimate 0 for its groups); a maze of one cell (robot cannot be on the
  shelter cell since robots start on paths → maze ≥ 2 cells); broadcasts that move no robot (self-loop; never
  improves cost, harmless); single-maze region (group `(0,)`); a formation with an absent bound key is dead, pruned.
  Tests: example region 1 → 21, region 2 → 16, region 3 → 34; a two-maze region sharing a component →
  `MazeShapeError`; a region whose robots can never be sheltered together → `NoBroadcastError` (e.g. two 1×2
  corridors, one with robot left/shelter right, the other robot right/shelter left: right broadcasts push both right).
- Verification: `advent-of-code-check 10 --examples` (p2 11424) · `advent-of-code-check 10 --diff` (brute2 vs part2,
  brute1 vs part1 on maze regions) · real input expected product of 33, 28, 32, 88, 517 from the exploratory A*
  (do not record as answer before submit). No size parameter → no measure-scaling.

## Test plan
Shared literals (define once per file that needs them; names use the vocabulary). Cells are `(row, col)`.
- `CORRIDOR_TEXT = "####\n#@S#\n####"`: walkable `{(1,1), (1,2)}`, robot `(1,1)`, shelter `(1,2)`. part1 = 1, part2 = 1.
  Its maze: positions `(1,1)=0`, `(1,2)=1`; `Maze(transitions=((0, 1), (0, 1), (0, 0), (1, 1)), start=0, shelter=1)`
  (up, down, left, right).
- `SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"`: two components split by a crystal column, one robot + one shelter each;
  robots `((1,1), (1,3))`, shelters `((2,1), (2,3))`; the cross pairs are unreachable (`inf`). part1 = 2, part2 = 1.
- `NO_MATCHING_TEXT = "######\n#@#@S#\n#.#.S#\n######"`: robot `(1,1)` is alone in its component, both shelters are
  across the crystal column → `region_cost` raises `NoMatchingError`; `placement_cost` raises `NoPlacementError`;
  `mazes_of` raises `MazeShapeError` matching `"holds 1 robots and 0 shelters"`.
- `SHARED_TEXT = "######\n#@@SS#\n######"`: two robots in one maze; distances `[[2, 3], [1, 2]]` → part1 = 4,
  `placement_cost` = 4; `mazes_of` raises `MazeShapeError` matching `"holds 2 robots and 2 shelters"`.
- `UNEVEN_TEXT = "####\n#@.#\n####"`: 1 robot, 0 shelters → `region_cost` raises `NoMatchingError` matching
  `"1 robots and 0 shelters"`; `mazes_of` raises `MazeShapeError` matching `"0 shelters for 1 robots"`.
- `OPPOSED_TEXT = "#######\n#@S#S@#\n#######"`: maze A robot left / shelter right, maze B robot right / shelter left.
  part1 = 2 (matrix `[[1, inf], [inf, 1]]`); `group_bound` of both mazes is exactly `{(1, 0): 0}`, so
  `fewest_broadcasts` raises `NoBroadcastError` (start `(0, 1)` not covered); `broadcast_brute_count` raises
  `NoBroadcastPlacementError`.
- `STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"`: maze A `(1,1)→(1,3)` (start 0, shelter 2), maze B
  `(2,4)→(3,4)` (start 0, shelter 1). part1 = 3, part2 = 3 (right, right, down), `broadcast_brute_count` = 3.
- `TWO_REGIONS_TEXT = CORRIDOR_TEXT + "\n\n" + "#####\n#@.S#\n#####"`: part1 = 1·2 = 2, part2 = 1·2 = 2.
- Example region costs (from `input/example1.txt`, split with `lib.parsing.blocks`): part 1 per region 28, 36, 48;
  part 2 per region 21, 16, 34; robots per region 3, 4, 3.

### smoke — `tests/test_smoke.py`
1. `day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})` runs example1 (p1 and p2) end to
   end; assert the returned seconds `< 1.0`.

### unit — `tests/unit/` (file names avoid clashing with `solution/test_region.py`, `test_matching.py`,
`test_brute.py`, `test_broadcast.py`, which stay as they are)
`tests/unit/test_region_parsing.py` (region.py):
1. `parse_region(CORRIDOR_TEXT) == Region(frozenset({(1, 1), (1, 2)}), ((1, 1),), ((1, 2),))`.
2. `parse_region("S@.@S")`: robots `((0, 1), (0, 3))`, shelters `((0, 0), (0, 4))` (sorted), walkable has 5 cells.
3. `distances_from(frozenset({(1, 1), (1, 2)}), (1, 1)) == {(1, 1): 0, (1, 2): 1}`.
4. Two components: `distances_from(parse_region(SPLIT_TEXT).walkable, (1, 1)) == {(1, 1): 0, (2, 1): 1}` (other side absent).

`tests/unit/test_robot_matching.py` (matching.py):
5. `region_cost(parse_region(SPLIT_TEXT)) == 2` (unreachable pairs are `inf`, no error).
6. `region_cost(parse_region(SHARED_TEXT)) == 4`.
7. `region_cost(parse_region(UNEVEN_TEXT))` → `NoMatchingError` matching `"1 robots and 0 shelters"` (count branch, only case besides fuzz).
8. `region_cost(parse_region(NO_MATCHING_TEXT))` → `NoMatchingError` matching `"no matching of robots"` (infeasible
   branch, only case besides fuzz); `isinstance(error.__cause__, ValueError)`.

`tests/unit/test_maze_transitions.py` (broadcast/maze.py):
9. `mazes_of(parse_region(CORRIDOR_TEXT)) == (Maze(((0, 1), (0, 1), (0, 0), (1, 1)), 0, 1),)` (covers both
   `_target_position` branches).
10. `predecessors(that maze) == (((0,), (1,)), ((0,), (1,)), ((0, 1), ()), ((), (0, 1)))`.
11. `mazes_of(parse_region(STAGGER_TEXT))`: two mazes, starts `(0, 0)`, shelters `(2, 1)`, in robot order.
12. `MazeShapeError` cases: `UNEVEN_TEXT` → `"0 shelters for 1 robots"` (count branch); `SHARED_TEXT` →
    `"holds 2 robots and 2 shelters"`; `NO_MATCHING_TEXT` → `"holds 1 robots and 0 shelters"` (`_only_shelter` branch).

`tests/unit/test_group_bounds.py` (broadcast/bound.py):
13. `group_bound(mazes_of(parse_region(CORRIDOR_TEXT))) == {(1,): 0, (0,): 1}`.
14. `group_bound(mazes_of(parse_region(OPPOSED_TEXT))) == {(1, 0): 0}`.
15. `group_bound(mazes_of(parse_region(STAGGER_TEXT)))[(0, 0)] == 3` and `[(2, 1)] == 0`.
16. `Estimate(((0,),), ({(1,): 0, (0,): 1},))`: `covers((0,))` True, `covers((2,))` False, `of((0,)) == 1`.
17. `estimate_for` group shapes: one maze (CORRIDOR) → `groups == ((0,),)`; two (STAGGER) → `((0, 1),)`; example
    region 1 (3 mazes) → `((0, 1), (0, 2), (1, 2))`.

`tests/unit/test_formation_search.py` (broadcast/search.py):
18. `fewest_broadcasts(parse_region(CORRIDOR_TEXT)) == 1`; `STAGGER_TEXT` → 3; `SPLIT_TEXT` → 1.
19. `fewest_broadcasts(parse_region(OPPOSED_TEXT))` → `NoBroadcastError` matching `"can never all be on a shelter"`.
20. Example regions: `[fewest_broadcasts(parse_region(block)) for block in blocks(example)] == [21, 16, 34]`.

`tests/unit/test_reference_brutes.py` (reference/brute.py, reference/broadcast_brute.py):
21. `placement_cost(parse_region(SHARED_TEXT)) == 4`; `SPLIT_TEXT` → 2; `NO_MATCHING_TEXT` → `NoPlacementError`
    matching `"never reached"`.
22. `broadcast_brute_count(parse_region(STAGGER_TEXT)) == 3`; `OPPOSED_TEXT` → `NoBroadcastPlacementError`.
23. `random_region_text(random.Random(seed))` for seeds 0..9: 5 lines of width 6, first/last line and first/last
    column all `#`, `text.count("@") == text.count("S")` in `{2, 3}`.
24. `random_maze_region_text(random.Random(seed))` for seeds 0..9: 5 lines, width `1 + 4k` with k in 1..3,
    `text.count("@") == k == text.count("S")`, and `mazes_of(parse_region(text))` does not raise.

### functional — `tests/test_functional.py` (literal text → `solve.parse` → `part1` / `part2`, expected by hand)
1. `CORRIDOR_TEXT`: part1 1, part2 1.
2. `SPLIT_TEXT`: part1 2, part2 1 (one down broadcast shelters both).
3. `STAGGER_TEXT`: part1 3, part2 3.
4. `TWO_REGIONS_TEXT`: `len(parse(...)) == 2`; part1 2, part2 2 (product over regions).
5. `SHARED_TEXT`: part1 4; part2 raises `MazeShapeError`.
6. `OPPOSED_TEXT`: part1 2; part2 raises `NoBroadcastError`.
7. `NO_MATCHING_TEXT`: part1 raises `NoMatchingError`.
8. `brute1` / `brute2` on `STAGGER_TEXT` equal 3 / 3; `TWO_REGIONS_TEXT` 2 / 2.

### acceptance — nothing to plan
`output/answers.json` holds example1 (p1 48384, p2 11424); `tests/test_days.py` checks them.

### property — `tests/test_property.py`
Seed strategy `seeds = st.integers(0, 2**32 - 1)`.
1. Differential part 1: `seeds`, `max_examples=30`; `puzzle = parse(gen(random.Random(n)))`; `part1 == brute1`.
2. Differential part 2: `seeds`, `max_examples=30`; same puzzle; `part2 == brute2`.
3. Matching exists iff placement reachable: `seeds`, `max_examples=40`; `region = parse_region(random_region_text(rng))`;
   `region_cost` raises `NoMatchingError` exactly when `placement_cost` raises `NoPlacementError`, else they are equal.
4. Broadcasts never beat the slowest robot alone: `seeds`, `max_examples=30`; for each region of `parse(gen(rng))`:
   `fewest_broadcasts(region) >= max(distances_from(region.walkable, r)[s])` over its mazes' robot/shelter pairs
   (pair robot i with the shelter of `mazes_of(region)[i]`).
5. Estimate is admissible, exact for ≤ 2 mazes: `seeds`, `max_examples=30`; `mazes = mazes_of(region)`,
   `start = tuple(m.start for m in mazes)`: `estimate_for(mazes).of(start) <= fewest_broadcasts(region)`, with
   equality when `len(mazes) <= 2`.
6. Bound is consistent: `seeds`, `max_examples=30`; for the group of the region's first `min(2, len(mazes))` mazes,
   every formation `f` in `group_bound(group)` other than the shelter formation has a direction whose moved formation `g`
   (`tuple(m.transitions[d][p] ...)`) is in the bound with `bound[g] == bound[f] - 1`; and no direction leads from
   `f` to a key with value `< bound[f] - 1`.
7. Region order independence: `seeds`, `max_examples=20`; `text = gen(rng)`; part1 and part2 of
   `"\n\n".join(reversed(blocks(text)))` equal those of `text`.
8. Parse counts: `seeds`, `max_examples=50`; `text = gen(rng)`: `len(parse(text)) == len(blocks(text))`, total robots
   == `text.count("@")`, total shelters == `text.count("S")`, every robot and shelter is in its region's `walkable`.

### fuzz — `tests/test_fuzz.py`
Documented: `parse` never raises and returns a `tuple` of `Region` (`grid_cells` accepts any text); `part1` returns
an `int` ≥ 0 or raises `NoMatchingError`; `part2` returns an `int` ≥ 0 or raises `MazeShapeError` / `NoBroadcastError`
(both `ValueError`); never `KeyError`, `IndexError`, `TypeError`, `RecursionError`, `deal` errors.
1. `st.text(alphabet="#.@S\nx ", max_size=40)` into `parse`, `max_examples=50`: result is a tuple of `Region`.
2. `st.text(max_size=30)` (any unicode) into `parse`, `max_examples=50`.
3. Small grids: height `st.integers(1, 3)`, width `st.integers(1, 4)`, rows of `st.text(alphabet="#.@S",
   min_size=width, max_size=width)` joined by `"\n"`, `max_examples=50`: `parse` then `part1` and `part2` obey the
   contract above (`""`-like regions with no robots: part2 returns 0 or raises; both fine).

### component — `tests/test_component.py`
The `broadcast/` subpackage has three modules with real logic working together.
1. maze.py as a whole: for every example region and every maze of `mazes_of`, for every direction `d` and position
   `p`: `q in predecessors(maze)[d][p]` ⇔ `maze.transitions[d][q] == p`; every position appears in exactly one
   predecessor tuple per direction.
2. bound.py as a whole: for example region 2 (4 mazes), `estimate = estimate_for(mazes)` has 6 groups;
   `estimate.covers(start)` and `estimate.of(start) <= 16`; `estimate.of(shelter_formation) == 0`.
3. search over the package: `fewest_broadcasts` on each example region equals `broadcast_brute_count` of the same
   region (21, 16, 34).

### regression — not applicable: attempts.json has no rejected answers (both parts right first try)

### performance — `tests/test_performance.py`
Part 2 is slow-prone (A* + 1151² bound; measured 5.41 s with runtime type checks, plan target < 3 s).
1. `puzzle = solve.parse(day_files.text("input.txt"))`; `part2(puzzle)` under `20` s and `part1(puzzle)` under `5` s,
   measured with `time.perf_counter`.

### contract — `tests/test_contract.py`
Add to `solution/` (named predicates next to the decorated function; both are cheap):
- `broadcast/bound.py`: `@deal.pre(is_small_group)` on `group_bound`; `is_small_group(group: tuple[Maze, ...]) -> bool`
  = `len(group) <= GROUP_SIZE` (a larger group explodes the reverse BFS). An empty group stays legal (empty region).
- `broadcast/bound.py`: `@deal.pre(is_covered)` on `Estimate.of`; `is_covered(estimate: Estimate, formation:
  Formation) -> bool` = `estimate.covers(formation)` (otherwise `of` would raise a bare `KeyError`).
Cases:
1. With contracts on: example1 gives `part1 == 48384`, `part2 == 11424`; `STAGGER_TEXT` part2 == 3.
2. Predicates directly: `is_small_group(mazes_of(STAGGER region))` True, `is_small_group(3 mazes of example region 1)`
   False; `is_covered(Estimate(((0,),), ({(1,): 0},)), (1,))` True, `(0,)` False.
3. Pre violation: `group_bound(mazes_of(parse_region(example region 1)))` (3 mazes) → `deal.PreContractError`.
4. Pre violation: `Estimate(((0,),), ({(1,): 0},)).of((0,))` → `deal.PreContractError`.

### Coverage map (single-case branches)
- `region_cost` count raise: unit 7 (+ fuzz); infeasible raise: unit 8, functional 7 (+ property 3).
- `mazes_of` count raise: unit 12 (`UNEVEN_TEXT`); `_only_shelter` raise: unit 12, functional 5.
- `_target_position` blocked branch: unit 9 and every maze; open branch: unit 9.
- `fewest_broadcasts` uncovered start: unit 19, functional 6. The heap-exhausted fall-through needs ≥ 3 mazes whose
  pairs each finish but not jointly; no literal is planned (branch only, the raise line is shared and covered).
- `_closed_formations` closed-skip and `_improves` second clause: example regions (unit 20, component 3).
- `placement_cost` raise: unit 21 (+ property 3). `broadcast_brute_count` raise: unit 22 (+ gen retries).
- `_solvable_region_text` `continue`, `_random_interior` retry, `_random_maze_cells` retries: only randomly (property
  1, 2, unit 23, 24); `_random_maze_cells`'s `< 2 paths` retry is rare and may stay uncovered (one line).
