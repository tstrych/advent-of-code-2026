# Day 09 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Vocabulary
- `board`: the whole input grid (`Board`, `parse_board`); not: mainboard, map, grid (except `lib.grid` calls).
- `cell`: a `(row, col)` position on the board (`lib.grid.Point`); row 0 is the top line, col 0 the left column.
- `tile`: the character at a cell: `#`, `.` or a shape character.
- `obstruction`: a `#` tile; never connects.
- `damaged`: a `.` tile (shape unknown at the start); not: unknown, blank, empty.
- `shape`: one of the six trace kinds, `Shape` enum valued by its character: `VERTICAL "|"`, `HORIZONTAL "-"`,
  `SOUTH_EAST "F"`, `SOUTH_WEST "7"`, `NORTH_EAST "L"`, `NORTH_WEST "J"`.
- `side`: one of the four orthogonal `lib.grid.Direction`s (NORTH, EAST, SOUTH, WEST) a shape may connect through.
  Each shape connects through exactly two sides: `|` N+S, `-` E+W, `F` S+E, `7` S+W, `L` N+E, `J` N+W.
- `link`: the boundary between a cell and its neighbour on one side, as a canonical key `Link = tuple[Point, Point]`
  (the two cells sorted; the second may lie outside the board). A link is `True` (connected) or `False`.
- `links`: the `dict[Link, bool]` of links decided so far.
- `deduced`: a damaged cell all four of whose links are decided (exactly two `True` → its shape).
- `print_time`: base time of a shape: `|` 2, `-` 3, `F` 5, `7` 7, `L` 11, `J` 13.
- `position_factor`: `1 + row + 1000 * col` for a cell.
- `candidates`: (brute only) the set of shapes still possible at a cell.
- `trace`: a tile with a shape, given or deduced; `solution/traces/` holds every module about them (all modules of
  File structure except `solve.py` and `constants.py`, to stay within 8 modules per package).
- `circuit` (part 2): the single closed loop of `True` links that passes through every non-obstruction cell exactly
  once (every damaged cell becomes a trace). `solution/circuit/` holds every part 2 module.
- `goal`: the number of non-obstruction cells = the number of `True` links in a complete circuit.
- `path`: a maximal chain of cells joined by `True` links that is not closed; a cell with no `True` link yet is a path
  of one cell.
- `end`: a cell at either extremity of a path (its own end when it has no `True` link).
- `partner`: the other end of an end's path (`partners: dict[Point, Point]`, kept symmetric; a lone cell is absent
  and counts as its own partner).
- `subloop`: a closed loop of `True` links that is not the whole circuit; forbidden in part 2 (part 1 boards, and
  `random_board_text`, may hold several rectangular ones).
- `traceable`: a cell inside the board that is not an obstruction, so it can hold a trace (`Board.traceable`).
- `undecided link`: a link absent from `links`.
- `pending`: the queue of cells still to settle (part 1's `propagate` and `Progress`).
- `filling` (brute only): a partial or complete assignment of shapes to traceable cells.
- `Progress`: part 2's mutable search record: `links`, `partners`, `connected_count` (number of `True` links), `goal`,
  `pending` (deque of cells to settle).
- `forced_links`: the links of one cell the degree rule decides (part 1's rule, shared by both parts).
- `guess`: a value tried for an undecided link during search, undone by discarding a copied `Progress`.
- `solutions` (brute only): circuits found by exhaustive enumeration of damaged cells' shapes.

## File structure
- `solution/constants.py`: `ROW_WEIGHT = 1`, `COL_WEIGHT = 1000`, `BASE_FACTOR = 1`, `OBSTRUCTION = "#"`,
  `DAMAGED = "."`, gen constants (`GEN_MAX_SIZE = 6`, `GEN_MAX_SUBLOOPS = 3`, `GEN_DAMAGE_CHANCE = 0.6`, `GEN_TRIES = 20`).
- `solution/shapes.py`: `class Shape(Enum)` (values above) with properties `sides -> frozenset[Direction]` and
  `print_time -> int` (both via `match self` or a dict built inside the property function, no module constants);
  `shape_with_sides(sides: frozenset[Direction]) -> Shape` (`ValueError` if no shape has exactly those sides).
- `solution/board.py`: `@dataclass(frozen=True) class Board: tiles: tuple[str, ...]; height: int; width: int` with
  `tile(cell) -> str`, `inside(cell) -> bool`, `cells() -> Iterator[Point]`, `traceable(cell) -> bool`,
  `traceable_cells() -> Iterator[Point]` (`shapes.py` also has `opposite_side(side) -> Direction`); `parse_board(text) -> Board`
  (`lib.parsing.lines`; every row must have the first row's width and only chars in `#.|-F7LJ`, else `ValueError`
  naming row/char).
- `solution/linking.py` (part 1 method, edge propagation): `link_of(cell, side) -> Link`,
  `starting_links(board) -> dict[Link, bool]`, `propagate(board) -> dict[Link, bool]`,
  `deduced_shapes(board, links) -> dict[Point, Shape]` covering every trace cell (given or deduced). If the module
  passes 200 lines or a function 20 statements, split the pending-cell step into `settle(board, links, cell) -> list[Link]`
  (returns the newly decided links).
- `solution/candidates.py` (brute method, shape-domain arc consistency): `starting_candidates(board) -> dict[Point, frozenset[Shape]]`,
  `prune(board) -> dict[Point, frozenset[Shape]]`.
- `solution/timing.py`: `position_factor(cell) -> int`, `total_print_time(shapes: Mapping[Point, Shape]) -> int`.
- `solution/generation.py`: `random_board_text(rng) -> str` (for `gen`).
- `solution/solve.py`: `parse`, `part1`, `part2`, `brute1`, `gen` wiring only. `type Puzzle = Board`.
- Tests first: `solution/test_shapes.py`, `test_board.py`, `test_linking.py`, `test_candidates.py`, `test_timing.py`,
  `test_generation.py`.

## Part 1
- Input size: 140×140 board; 13282 damaged, 604 obstructions, ≈5.7k given traces.
- Parse format: lines of equal width over `#.|-F7LJ` → `Board` (tiles kept as row strings).
- Target complexity: O(cells) propagation with a work queue, each cell revisited ≤ 4 times → ≈ 1e5 ops. Instant.
- Algorithm:
  1. `link_of(cell, side)`: `other = side.step(cell)`; return `(min(cell, other), max(cell, other))`. The same link
     is reached from both of its cells.
  2. `starting_links(board)`: for every cell and every side: if the cell is an obstruction or the neighbour is outside the
     board → link `False`; if the tile is a shape → link `side in Shape(tile).sides`. Setting an already
     decided link to the other value raises `ValueError(f"tiles disagree about link {link}")` (two given traces, or a
     trace pointing at an obstruction/edge). Damaged cells set nothing themselves.
  3. `propagate(board)`: `links = starting_links(board)`; `pending = deque` of all damaged cells. Pop a cell; collect
     `connected` = its sides whose link is `True`, `undecided_sides` = sides whose link is undecided. If
     `undecided_sides` is empty, skip. If `len(connected) == 2` → decide every undecided side `False`; elif
     `len(connected) + len(undecided_sides) == 2` → decide every undecided side `True`; if `len(connected) > 2` or
     `len(connected) + len(undecided_sides) < 2` raise `ValueError(f"no shape fits damaged cell {cell}")`. Whenever a
     link is decided, push both of its cells that are damaged and inside the board back on `pending`. Loop until
     `pending` is empty (fixpoint). Return links.
  4. `deduced_shapes(board, links)`: given trace cells → `Shape(tile)`; damaged cells whose four links are all decided →
     `shape_with_sides(sides with True)`; other damaged cells and obstructions are omitted.
  5. `total_print_time(shapes)` = `sum(shape.print_time * position_factor(cell))`, `position_factor((row, col)) =
     BASE_FACTOR + ROW_WEIGHT * row + COL_WEIGHT * col`.
  6. `part1(board) = total_print_time(deduced_shapes(board, propagate(board)))`.
- `brute1` (independent: arc consistency over shape candidates, no links):
  1. `starting_candidates`: given trace → `{Shape(tile)}`; damaged → every shape none of whose sides leads outside the
     board or into an obstruction; obstructions absent from the map.
  2. `prune`: repeat full sweeps until nothing changes: for each damaged cell and each candidate shape, for each side:
     `wants = side in shape.sides`; the neighbour (outside/obstruction → offers only `False`; otherwise the set
     `{opposite(side) in s.sides for s in candidates[neighbour]}`) must offer `wants`; drop shapes lacking support.
     Opposite side: `opposite_side(side)` (`traces/shapes.py`, via `lib.grid.negated`).
  3. `brute1 = total_print_time({cell: only shape for cells with exactly one candidate})`.
  Both methods compute the same fixpoint (each link touches exactly two cells and the "exactly two sides" rule's
  arc consistency is precisely step 3's two rules), so `--diff` must agree.
- `gen(rng)` via `random_board_text(rng)` (always solvable, so no `ValueError` path): height and width
  `rng.randint(2, GEN_MAX_SIZE)`; all tiles start `#`; up to `GEN_MAX_SUBLOOPS` times (each with up to `GEN_TRIES` tries)
  pick a random rectangle `top < bottom`, `left < right` inside the board whose border cells are all still `#`
  and draw its subloop (`F` top-left, `7` top-right, `L` bottom-left, `J` bottom-right, `-` top/bottom edges, `|` sides);
  then each trace tile becomes `.` with chance `GEN_DAMAGE_CHANCE`. Render rows joined by `\n`.
- Edge cases / traps: links to outside the board are `False` (corner cells forced); an obstruction's links are all
  `False`; given traces are never changed; undeducible damaged cells add 0; columns weigh 1000, rows 1 (not the other
  way round: example 2 total 50104 checks it).
- Verified by the planner (a since-removed `explore.py` doing exactly steps 1–5): the deduced boards equal the
  puzzle's shown final boards for all three examples (totals 290521, 50104, 1853455), the real input has no
  disagreeing links, deduces 11449 of 13282 damaged cells, total `8055099007`.
- Verification: `advent-of-code-check 9 --examples` (ex1 290521, ex2 50104, ex3 1853455), `advent-of-code-check 9 --diff`.

## Part 2
- Question: fill every damaged cell so that all traces form one circuit (a Hamiltonian cycle over all 18996
  non-obstruction cells); answer = `total_print_time` of all 18996 shapes. Example answers: ex1 662985, ex2 50104
  (already one circuit), ex3 2663193.
- What scaled up: part 1 left 1833 damaged cells undeduced; now all must be decided under a global constraint.
- Naive cost: guessing shapes of 1833 cells → 2^1833. Impossible.
- Escape route: constraint propagation with one extra local rule, the **subloop rule**: an undecided link between
  the two ends of the same path must be `False` unless setting it `True` completes the circuit
  (`connected_count + 1 == goal`). Ends/partners are maintained incrementally in O(1) per `True` link.
  Backtracking on a guess only as a fallback when propagation stalls.
- Verified by the planner (since-removed `explore.py` implementing exactly steps 1–7 below): ex1 662985, ex2 50104,
  ex3 2663193; real input: propagation alone decides every link (search nodes = 1, no guess), 18996 shapes,
  total `8729634752`, 0.5 s.
- Target complexity: O(links) ≈ 4e4 links, each cell settled ≤ ~6 times → ≈ 2e5 ops, < 1 s.
- File structure (new subpackage `solution/circuit/` with `__init__.py`; part 2 tests live in `tests/unit/`):
  - Tidy first (structural, separate step, checks green before and after): in `traces/linking.py` extract
    `forced_links(links: Mapping[Link, bool], cell: Point) -> dict[Link, bool]` from `_settle`: counts `connected`
    and `undecided_links` of the cell's four links; raises `ValueError(f"no shape fits damaged cell {cell}")` as now;
    returns `dict.fromkeys(undecided_links, connected != SIDES_PER_SHAPE)` when
    `SIDES_PER_SHAPE in {connected, reachable}` and `undecided_links` is non-empty, else `{}`. `_settle` becomes `forced = forced_links(links, cell); links.update(forced);
    return list(forced)`. Also make `_links_around` public as `links_around(cell) -> dict[Direction, Link]`.
    Tests for `forced_links` in `test_linking.py` first.
  - `circuit/progress.py`: `@dataclass class Progress` (fields per Vocabulary; `pending: deque[Point]` with
    `field(default_factory=deque)`), method `copy() -> Progress` (new dicts, empty pending);
    `class BrokenCircuitError(ValueError)`; `assign(progress, link, *, connected: bool) -> None` (step 3);
    `starting_progress(board) -> Progress` (step 2).
  - `circuit/closing.py`: `settle(board, progress, cell) -> None` (step 4), `run(board, progress) -> None` (step 5),
    `undecided_link(board, progress) -> Link` raising `LookupError` when none (split: `has_undecided(board, progress)
    -> bool`, step 6), `complete(board, progress) -> Progress` (step 6 search), `circuit_shapes(board) ->
    dict[Point, Shape]` (step 7).
  - `circuit/enumeration.py` (brute2): `circuit_solutions(board, limit: int) -> list[dict[Point, Shape]]`.
  - `circuit/growth.py` (gen): `random_circuit_text(rng) -> str`.
  - `constants.py` adds `GEN_CIRCUIT_SIZE = 5`, `GEN_GROWTH_STEPS = 30`, `UNIQUE_LIMIT = 2`.
  - `solve.py`: `part2(puzzle) = total_print_time(circuit_shapes(puzzle))`; `brute2(puzzle)`: `solutions =
    circuit_solutions(puzzle, UNIQUE_LIMIT)`; if `len(solutions) != 1` raise `ValueError(f"expected exactly one
    circuit, found {len(solutions)}")`; return `total_print_time(solutions[0])`. `gen(rng)` now returns
    `random_circuit_text(rng)` (single-circuit boards are also valid part 1 boards, so `--diff` of part 1 still works;
    keep `random_board_text` and its tests).
  - Tests first: `tests/unit/test_progress.py`, `test_closing.py`, `test_enumeration.py`, `test_growth.py` (not in
    `solution/`: its test files count toward the 8-modules-per-package limit).
- Algorithm:
  1. `goal = number of non-obstruction cells`.
  2. `starting_progress(board)`: `progress = Progress({}, {}, 0, goal)`; for every `(link, connected)` of
     `starting_links(board)` call `assign` (this builds paths from given traces; a subloop among given traces raises);
     then `progress.pending.extend(every non-obstruction cell)`.
  3. `assign(progress, link, connected)`: if the link is decided: equal value → return, other value → raise
     `BrokenCircuitError(f"link {link} is already {known}")`. Store it; push both cells of the link on `pending`.
     If `False` → done. If `True`: `first, second = link`; `end_a = partners.get(first, first)`, `end_b =
     partners.get(second, second)`. If `end_a == second` (closing a loop): raise `BrokenCircuitError(f"subloop at
     {link}")` unless `connected_count + 1 == goal`; increment `connected_count`; return. Otherwise increment
     `connected_count`, `partners.pop(first)`, `partners.pop(second)` (both with default; order matters: pop before
     writing), `partners[end_a] = end_b`, `partners[end_b] = end_a`, push `end_a`, `end_b` on `pending`.
  4. `settle(board, progress, cell)`: skip cells outside or obstructions. `forced = forced_links(progress.links,
     cell)`; if non-empty, `assign` each and return. Else, subloop rule: if the cell has exactly one `True` link and
     `connected_count + 1 < goal`: `other = partners[cell]`; `closing = link_of`-style canonical `(min, max)` of
     `cell, other`; if `closing` is one of the cell's undecided links (i.e. `other` is an orthogonal neighbour),
     `assign(closing, connected=False)`.
  5. `run`: pop `pending` until empty, `settle` each. `ValueError` (from `forced_links`) and `BrokenCircuitError`
     both mean contradiction.
  6. `complete(board, progress)`: `run`; on `ValueError` re-raise. If no undecided link remains: return progress if
     `connected_count == goal` else raise `BrokenCircuitError`. Else `link = undecided_link(...)` (first undecided link
     of any end in `partners`, else of any non-obstruction cell in row-major order); for `connected` in `(True,
     False)`: `child = progress.copied()`; try `assign(child, link, connected=...)` then `return complete(board, child)`;
     `except ValueError: continue`. If both fail raise `BrokenCircuitError(f"no circuit through {link}")`.
     (Real input never guesses; this fallback only serves small generated boards.)
  7. `circuit_shapes(board) = deduced_shapes(board, complete(board, starting_progress(board)).links)` — every
     non-obstruction cell now has a shape. `part2 = total_print_time(...)`.
- `brute2` via `circuit_solutions(board, limit)` (independent, no propagation, no partners): depth-first over cells in
  row-major order; each non-obstruction cell gets a shape: given traces keep theirs, damaged cells try all six. A
  shape is accepted only if: its north side agrees with the shape above (`SOUTH in above.sides`, or `False` when the
  above cell is outside/obstruction) and likewise its west side with the cell to the left; its east/south sides do
  not lead outside the board or into an obstruction. Obstructions are skipped. At the end (every cell assigned),
  follow the circuit from the first non-obstruction cell via its shapes' sides and accept only if the walk returns
  to the start after visiting exactly `goal` cells (east/south consistency is then implied). Collect accepted
  assignments, stop when `limit` are found.
- `gen(rng)` via `random_circuit_text(rng)`:
  1. `height, width = rng.randint(2, GEN_CIRCUIT_SIZE)` each; `circuit` = the 2×2 cycle at a random top-left
     `(row, col)`, kept as an ordered list of cells.
  2. `GEN_GROWTH_STEPS` times: pick a random index `i`; `a, b = circuit[i], circuit[(i+1) % len(circuit)]`; pick a random
     side perpendicular to `a→b`; `a2, b2` = `a`, `b` stepped that side; if both are inside the board and not in
     the circuit, insert `a2, b2` between `a` and `b` (the circuit stays one cycle). Otherwise skip.
  3. Tiles: circuit cells get the shape whose sides point to their two circuit neighbours (`shape_with_sides`); other
     cells `#`.
  4. Damage: for each circuit cell in random order, with chance `GEN_DAMAGE_CHANCE` set it `.` and keep that only if
     `len(circuit_solutions(board, UNIQUE_LIMIT)) == 1`, else restore it. Render rows joined by `\n`.
  This guarantees exactly one circuit, so `brute2` never raises and `part2` must agree.
- Edge cases / traps: a board that is already one circuit (ex2); the closing link of the very last path is legal
  only when `connected_count + 1 == goal`; a lone cell is its own partner (so `partners.get(x, x)`); never set
  `partners[x]` before popping `first`/`second` (when `first` was lone, `end_a == first` must be re-written); an
  obstruction-free row edge forces corners as in part 1; part 1 code must keep returning 8055099007.
- Complexity of brute2: ≤ 2 viable shapes per cell after north/west constraints → ≤ 2^25 on 5×5, far less in
  practice with the edge pruning; fine for `--diff`.
- Verification: `advent-of-code-check 9 --examples` (p2: 662985, 50104, 2663193) · `advent-of-code-check 9 --diff`
  (part2 vs brute2 on gen boards) · real `in.p2` expected `8729634752` (planner's explore, unsubmitted) · no size
  parameter, so no `advent-of-code-measure-scaling`.

## Test plan
Shared literals (define once per file that needs them, named by the vocabulary):
- `CIRCUIT_BOARD_TEXT = "F-7\n|#|\nL-J"` (example 2: one given circuit around an obstruction; p1 = p2 = 50104).
- `SQUARE_TEXT = "..\n.."` (2×2 all damaged; corners forced to `F 7 / L J`; p1 = p2 = 20060:
  F 5·1 + 7 7·1001 + L 11·2 + J 13·1002).
- `STRIP_TEXT = "....\n...."` (2×4 all damaged; part 1 deduces only the 4 corners → 60060 = 5 + 7·3001 + 11·2 +
  13·3002; part 2's unique circuit is the perimeter, the four middle cells `-` add 3·1001 + 3·2001 + 3·1002 + 3·2002
  = 18018 → 78078). This is the only literal board where part 2 needs the **subloop rule**: the end `(0, 1)` has
  partner `(1, 1)`, so link `((0, 1), (1, 1))` becomes `False`.
- `TWIN_SUBLOOPS_TEXT = "F7..\nLJ.."` (given 2×2 subloop plus a damaged 2×2; part 1 = 112120 = 20060 + F 5·2001 + 7 7·3001
  + L 11·2002 + J 13·3002; part 2 raises `BrokenCircuitError` matching `"subloop"` from `starting_progress`).
- `ODD_TEXT = "...\n...\n..."` (9 cells, no circuit exists; part 2 guesses and fails).
- `BIG_SQUARE_TEXT = "....\n....\n....\n...."` (4×4 all damaged, exactly 6 circuits).
- Small-board strategy `boards(max_side)`: `st.integers(1, max_side)` height and width, then rows of
  `st.text(alphabet="#.|-F7LJ", min_size=width, max_size=width)` joined by `"\n"`.

### smoke — `tests/test_smoke.py`
1. `day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})` runs examples 1–3 (p1 and p2)
   end to end; assert the returned seconds `< 1.0`.

### unit — `tests/unit/` (new files; names avoid clashing with `solution/test_*.py` and the existing
`tests/unit/test_progress.py`, `test_closing.py`, `test_enumeration.py`, `test_growth.py`, which stay as they are)
`tests/unit/test_shape_sides.py` (traces/shapes.py):
1. `Shape("F").sides == frozenset({Direction.SOUTH, Direction.EAST})`; `Shape("|").sides == {NORTH, SOUTH}`;
   `Shape("J").sides == {NORTH, WEST}`.
2. `[shape.print_time for shape in Shape] == [2, 3, 5, 7, 11, 13]` (enum order `| - F 7 L J`).
3. For every shape: `shape_with_sides(shape.sides) is shape`.
4. `shape_with_sides(frozenset({Direction.NORTH}))` → `ValueError` matching `r"expected the two sides of a shape, got \['NORTH'\]"`;
   `shape_with_sides(frozenset({NORTH, EAST, SOUTH}))` → `ValueError` (only direct cases of the raise).

`tests/unit/test_board_reading.py` (traces/board.py):
5. `parse_board(CIRCUIT_BOARD_TEXT)`: `height == 3`, `width == 3`, `tile((1, 1)) == "#"`, `tile((0, 2)) == "7"`.
6. `inside`: `(2, 2)` True, `(0, 0)` True, `(3, 0)` False, `(0, -1)` False, `(-1, 1)` False.
7. `list(parse_board(SQUARE_TEXT).cells()) == [(0, 0), (0, 1), (1, 0), (1, 1)]` (row-major order).
8. `parse_board("F-7\n|#")` → `ValueError` matching `"row 1 has width 2, expected 3"` (width branch).
9. `parse_board("F-x")` → `ValueError` matching `r"row 0 has unexpected chars \['x'\]"` (char branch).
10. `parse_board("\n\nF7\nLJ\n\n")` equals `parse_board("F7\nLJ")` (outer blank lines dropped).

`tests/unit/test_link_rules.py` (traces/linking.py):
11. `link_of((1, 1), Direction.NORTH) == ((0, 1), (1, 1))`; `link_of((1, 1), Direction.SOUTH) == ((1, 1), (2, 1))`;
    `link_of((0, 0), Direction.WEST) == ((0, -1), (0, 0))`; `link_of((0, 0), EAST) == link_of((0, 1), WEST)`.
12. `links_around((0, 0))` has keys `Direction.orthogonal()` and value `((0, 0), (0, 1))` at EAST.
13. `starting_links(parse_board("F7\nLJ"))` has 12 entries, exactly 4 of them `True` (the inner links).
14. `starting_links(parse_board(SQUARE_TEXT))` has 8 entries, all `False` (only edge links; damaged cells set nothing).
15. `starting_links(parse_board("F#"))` → `ValueError` matching `"tiles disagree about link"` (only direct case of `_record`'s raise).
16. `forced_links` on cell `(0, 0)` with `n = ((-1, 0), (0, 0))`, `e = ((0, 0), (0, 1))`, `s = ((0, 0), (1, 0))`, `w = ((0, -1), (0, 0))`:
    - `{}` → `{}` (4 undecided, nothing forced);
    - `{n: False, w: False}` → `{e: True, s: True}`;
    - `{e: True, s: True}` → `{n: False, w: False}`;
    - `{n: True, e: False, s: True, w: False}` → `{}` (all decided);
    - `{n: True, e: True, s: True}` → `ValueError` matching `r"no shape fits damaged cell \(0, 0\)"` (too many);
    - `{n: False, e: False, w: False}` → `ValueError` (too few reachable).
17. `propagate(parse_board(SQUARE_TEXT))` has 12 entries, 4 `True`.
18. `deduced_shapes(board, propagate(board))` for `STRIP_TEXT` has exactly keys `{(0, 0), (0, 3), (1, 0), (1, 3)}`
    with `F, 7, L, J`; for `CIRCUIT_BOARD_TEXT` has 8 keys, `(1, 1)` absent (obstruction omitted).

`tests/unit/test_candidate_pruning.py` (traces/candidates.py):
19. `starting_candidates(parse_board(SQUARE_TEXT)) == {(0, 0): {F}, (0, 1): {7}, (1, 0): {L}, (1, 1): {J}}`.
20. `starting_candidates(parse_board("...\n..."))[(0, 1)] == {HORIZONTAL, SOUTH_EAST, SOUTH_WEST}`;
    `starting_candidates(parse_board(CIRCUIT_BOARD_TEXT))` has no key `(1, 1)` and `{Shape("|")}` at `(1, 0)`.
21. `prune(parse_board("...\n..."))[(0, 1)] == {HORIZONTAL}`; `prune(parse_board(STRIP_TEXT))[(0, 1)] ==
    {HORIZONTAL, SOUTH_WEST}` (undecidable, two candidates stay).

`tests/unit/test_print_time.py` (traces/timing.py):
22. `position_factor((0, 0)) == 1`, `((2, 3)) == 3003`, `((5, 0)) == 6`.
23. `total_print_time({}) == 0`; `total_print_time({(0, 1): Shape.HORIZONTAL}) == 3003`;
    `total_print_time({(1, 0): Shape.NORTH_WEST}) == 26`.

`tests/unit/test_board_generation.py` (traces/generation.py):
24. For `n in range(10)`: `board = parse_board(random_board_text(random.Random(n)))`: `2 <= height, width <= 6`,
    every tile in `"#.|-F7LJ"`, and `propagate(board)` does not raise.

`tests/unit/test_circuit_record.py` (circuit/progress.py):
25. Joining paths: `progress = Progress({}, {}, 0, 4)`; assign `((0,0),(0,1))` True → `partners == {(0,0): (0,1),
    (0,1): (0,0)}`, `connected_count == 1`; assign `((0,1),(1,1))` True → `partners == {(0,0): (1,1), (1,1): (0,0)}`;
    assign `((1,0),(1,1))` True → `partners == {(0,0): (1,0), (1,0): (0,0)}`, count 3; assign `((0,0),(1,0))` True →
    count 4 (closing the whole circuit is legal), partners unchanged.
26. Same first three assigns with `goal = 5`, then `((0,0),(1,0))` True → `BrokenCircuitError` matching
    `r"subloop at \(\(0, 0\), \(1, 0\)\)"`.
27. `assign` of a `False` link: stored, `connected_count` stays 0, `partners` stays `{}`, both cells in `pending`.
28. Re-assigning the same value is a no-op (pending unchanged in length); the other value → `BrokenCircuitError`
    matching `"already decided the other way"`; `BrokenCircuitError` is a subclass of `ValueError`.
29. `copy()`: equal links/partners/counts, empty `pending`; mutating the copy's `links` and `partners` leaves the
    original unchanged.
30. `starting_progress(parse_board(CIRCUIT_BOARD_TEXT))`: `goal == 8`, `connected_count == 8` (given circuit closes on its
    last link); `starting_progress(parse_board(TWIN_SUBLOOPS_TEXT))` → `BrokenCircuitError` matching `"subloop"`.

`tests/unit/test_circuit_closing.py` (circuit/closing.py):
31. `settle(board, progress, (-1, 0))` and `settle` on the obstruction `(1, 1)` of `CIRCUIT_BOARD_TEXT` change nothing
    (links dict equal before/after; the skip branch).
32. Subloop rule: `board = parse_board(STRIP_TEXT)`, `progress = starting_progress(board)`, `run(board, progress)` →
    `progress.links[((0, 1), (1, 1))] is False`, `connected_count == 8`, `has_undecided` False.
33. `undecided_link(board, starting_progress(board))` for `SQUARE_TEXT` → `((0, 0), (0, 1))` (first undecided link of
    the first cell; NORTH is decided `False`); after `complete` → `LookupError` matching `"every link is decided, 4 of 4 connected"`.
34. `has_undecided` True on `starting_progress(SQUARE board)`, False after `complete`.
35. Guess success: `shapes = circuit_shapes(parse_board(BIG_SQUARE_TEXT))` has 16 keys and is one of
    `circuit_solutions(board, 10)` (propagation stalls on the 4×4, so `_guess` returns through `_with_guess`).
36. Propagation failure before any guess: `complete(board, starting_progress(board))` on `ODD_TEXT` →
    `BrokenCircuitError` matching `"subloop at"` (the four corners force `F 7 / L J`, which sets all 8 perimeter
    links `True`; the last of them closes an 8-cell loop while `goal == 9`, so `assign` raises inside `run`; the
    message must not match `"no circuit through"`, since `_guess` is never reached).
37. `circuit_shapes(parse_board("#"))` → `{}` (goal 0, nothing undecided, `connected_count == goal`).

`tests/unit/test_filling_search.py` (circuit/enumeration.py):
38. `circuit_solutions(parse_board(STRIP_TEXT), 5)` → exactly one dict: corners `F 7 / L J`, middles `HORIZONTAL`.
39. `len(circuit_solutions(parse_board(BIG_SQUARE_TEXT), 10)) == 6`; with `limit = 2` → 2.
40. `circuit_solutions(parse_board("F7F7\nLJLJ"), 5) == []` (one filling, two subloops: `_is_one_circuit` False branch);
    `circuit_solutions(parse_board(ODD_TEXT), 5) == []`.

`tests/unit/test_circuit_generation.py` (circuit/growth.py):
41. For `n in range(5)`: `board = parse_board(random_circuit_text(random.Random(n)))`: sides in `2..5`, and
    `len(circuit_solutions(board, 2)) == 1`.

`tests/unit/test_wiring.py` (solve.py):
42. `brute1(parse(CIRCUIT_BOARD_TEXT)) == 50104`; `brute1(parse(STRIP_TEXT)) == 60060`.
43. `brute2(parse(STRIP_TEXT)) == 78078`; `brute2(parse(ODD_TEXT))` → `ValueError` matching
    `"expected exactly one circuit, found 0"`; `brute2(parse(BIG_SQUARE_TEXT))` → matching `"found 2"`.
44. `parse(gen(random.Random(3)))` is a `Board` with `2 <= height, width <= 5`.

### functional — `tests/test_functional.py` (literal text → `parse` → `part1` / `part2`, expected by hand)
1. `SQUARE_TEXT` → `part1` 20060, `part2` 20060; `"F7\nLJ"` → both 20060 (damaged vs given give the same total).
2. `"F-7\nL.J"` → `part1` 46069 and `part2` 46069 (the damaged middle becomes `-`: 3·1002 = 3006).
3. `"...\n..."` → `part1` 46069 (everything deducible from the corners), `part2` 46069.
4. `STRIP_TEXT` → `part1` 60060 (middles undeduced add 0), `part2` 78078 (subloop rule).
5. `TWIN_SUBLOOPS_TEXT` → `part1` 112120; `part2` raises `BrokenCircuitError` matching `"subloop"`.
6. `CIRCUIT_BOARD_TEXT` → both 50104 (already one circuit; obstruction adds nothing).
7. `"#"` → `part1` 0, `part2` 0.
8. `"#.#"` → `part1` raises `ValueError` matching `r"no shape fits damaged cell \(0, 1\)"`; `"."` → `part2` raises `ValueError`.
9. `"F#"` → `parse` succeeds, `part1` raises `ValueError` matching `"tiles disagree"`.
10. `ODD_TEXT` → `part2` raises `BrokenCircuitError`.

### acceptance — nothing to plan
`output/answers.json` holds example1 (290521 / 662985), example2 (50104 / 50104), example3 (1853455 / 2663193);
`tests/test_days.py` checks them.

### property — `tests/test_property.py`
1. Differential part 1: `n = st.integers(0, 2**32 - 1)`, `max_examples=30`; `board = parse(gen(random.Random(n)))`;
   `part1(board) == brute1(board)`; same for `random_board_text` boards (several subloops, `max_examples=30`).
2. Differential part 2: `n = st.integers(0, 2**32 - 1)`, `max_examples=20`; `board = parse(gen(random.Random(n)))`;
   `part2(board) == brute2(board)` and `part2(board) >= part1(board)` (part 2 only adds shapes; all print times > 0).
3. Part 2 output is a circuit: same strategy, `max_examples=20`; `shapes = circuit_shapes(board)` covers every
   non-obstruction cell and is in `circuit_solutions(board, 2)`.
4. Given traces are never changed: same strategy, `max_examples=30`; for every cell whose tile is a shape,
   `deduced_shapes(board, propagate(board))[cell] == Shape(tile)` and `circuit_shapes(board)[cell] == Shape(tile)`.
5. Order independence of the total: `st.dictionaries(st.tuples(st.integers(0, 50), st.integers(0, 50)),
   st.sampled_from(Shape), max_size=20)`, `max_examples=50`; `total_print_time` of the dict equals that of the
   dict rebuilt in reversed item order, and equals the sum of single-cell totals.
6. Round trip: `boards(4)` with only shape/`#` chars, `max_examples=50`: `"\n".join(parse_board(text).tiles) == text`.
7. Link symmetry: cells `st.tuples(st.integers(-5, 5), st.integers(-5, 5))`, side `st.sampled_from(Direction.orthogonal())`,
   `max_examples=50`: `link_of(cell, side) == link_of(side.step(cell), opposite side)` and the link is sorted.

### fuzz — `tests/test_fuzz.py`
Documented: `parse` returns a `Board` or raises `ValueError`; `part1` / `part2` on a parsed board return an `int` ≥ 0
or raise `ValueError` (`BrokenCircuitError` included); never `KeyError`, `IndexError`, `TypeError`, `RecursionError`.
1. `st.text(alphabet="#.|-F7LJ\nx ", max_size=40)` into `parse`, `max_examples=50`.
2. `st.text(max_size=30)` (any unicode) into `parse`, `max_examples=50` (`""` → a `Board` of width 0 is fine).
3. `boards(3)` (equal-width rows of `#.|-F7LJ`, ≤ 3×3), `max_examples=50`: `parse` succeeds, then `part1` and
   `part2` each return an `int` ≥ 0 or raise `ValueError`.

### component — `tests/test_component.py`
`traces/linking.py`, `traces/candidates.py`, `circuit/progress.py` and `circuit/closing.py` each combine several
functions with real logic.
1. traces: for `STRIP_TEXT`, `"...\n..."`, `CIRCUIT_BOARD_TEXT`, `TWIN_SUBLOOPS_TEXT`: the cells `prune` leaves with one
   candidate are exactly the keys of `deduced_shapes(board, propagate(board))`, with the same shapes.
2. circuit: for `STRIP_TEXT` and `CIRCUIT_BOARD_TEXT`: `progress = starting_progress(board)`, `run(board, progress)`,
   then `deduced_shapes(board, progress.links) == circuit_solutions(board, 2)[0]` and
   `progress.connected_count == progress.goal`.
3. circuit with search: `complete(board, starting_progress(board))` on `BIG_SQUARE_TEXT` returns a progress with
   `connected_count == 16` and every link of every cell decided.

### regression — not applicable: attempts.json has no rejected answers (both parts right first try)

### performance — `tests/test_performance.py`
Part 2 is the slow-prone part (a search fallback exists; measured 0.86 s, part 1 0.29 s).
1. `board = solve.parse(day_files.text("input.txt"))`; `part2(board)` finishes in under `10` s and `part1(board)`
   in under `5` s, measured with `time.perf_counter` (plan target < 1 s; headroom for runtime type checks).

### contract — `tests/test_contract.py`
Add to `solution/` (predicates as named module-level functions next to the decorated function); both sit on
functions called only a few times per run, so they cost nothing measurable:
- `traces/timing.py`: `@deal.post(is_not_negative)` on `total_print_time`; `is_not_negative(total: int) -> bool` =
  `total >= 0`.
- `circuit/enumeration.py`: `@deal.pre(has_positive_limit)` on `circuit_solutions`;
  `has_positive_limit(board: Board, limit: int) -> bool` = `limit >= 1` (a limit of 0 silently returns `[]`, which
  makes `brute2` and `random_circuit_text` misreport uniqueness).
Cases:
1. With contracts on: examples 1–3 give their `answers.json` values for `part1`/`part2`; `brute2(parse(STRIP_TEXT)) == 78078`.
2. Predicates directly: `is_not_negative(0)` True, `is_not_negative(-8)` False; `has_positive_limit(board, 1)` True,
   `has_positive_limit(board, 0)` False.
3. Post violation: `total_print_time({(-5, 0): Shape.VERTICAL})` (2·(1 − 5) = −8) → `deal.PostContractError`.
4. Pre violation: `circuit_solutions(parse_board(SQUARE_TEXT), 0)` → `deal.PreContractError`.

### Coverage map (single-case branches)
- `shape_with_sides` raise: unit 4 only. `parse_board` width raise: unit 8 (+ fuzz); char raise: unit 9 (+ fuzz).
- `_record` raise: unit 15, functional 9. `forced_links` raise: unit 16, functional 8; empty-`{}` return: unit 16.
- `deduced_shapes` undeduced damaged cell skipped: unit 18, functional 4; obstruction branch: unit 18, functional 6.
- `_join` closing legal: unit 25, unit 30, every part 2 success; subloop raise: unit 26, unit 30, functional 5.
- `assign` other-value raise: unit 28 (and every failed guess); same-value return: unit 28.
- `settle` skip branch: unit 31; `_forbid_subloop` assigning `False`: unit 32, functional 4 only.
- `undecided_link` `LookupError`: unit 33 only. `_guess` success: unit 35, component 3; failure raise: no literal board (it needs propagation to stall on a board with no circuit; `ODD_TEXT` fails earlier,
  in propagation: unit 36, functional 10).
- `complete`'s `connected_count != goal` raise is unreachable in practice (every decided cell has two `True` links
  and `_join` forbids subloops); leave it uncovered, it is one line well under the 10 % allowance.
- `_is_one_circuit` False: unit 40. `brute2` raise: unit 43. `random_board_text` / `random_circuit_text`: unit 24, 41,
  property 1–4.
