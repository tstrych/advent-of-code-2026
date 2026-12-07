# Day 01 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution/solve.py` only (tiny day). `explore.py` is planner analysis; leave it alone.

## Part 1
- Task: input is a list of integer IDs, one per line. Find the 3 IDs that occur most often; answer = product of those 3 IDs (the IDs themselves, not their counts).
- Input size (from peek): 1975 lines, each a 3-digit int (100..999), 500 distinct IDs. Real input top counts: 7, 6, 6, then 5 → no tie at rank 3 boundary (example also tie-free: 57×6, 43×5, 76×4).
- Parse format → types: `type Puzzle = tuple[int, ...]`; `parse(text)` = `tuple(int(line) for line in lines(text))` (`from lib.parsing import lines`).
- Target complexity / est. ops: O(n log n), ~1e4 ops, instant.
- Algorithm:
  1. `PICK_COUNT = 3` lives in `solution/constants.py` (already there); import it, no module constants in `solve.py`.
  2. `count_ids(ids: Puzzle) -> Counter[int]` — `collections.Counter(ids)`.
  3. `part1(puzzle) -> int`: `most_common = count_ids(puzzle).most_common(PICK_COUNT)`; return `math.prod(id_value for id_value, _ in most_common)`.
  4. If fewer than `PICK_COUNT` distinct IDs, raise `ValueError` with the distinct count in the message (via a small helper so part2 can reuse it).
- Edge cases / traps: multiply IDs, not counts. No ties at the boundary in either input, so no tie-break rule needed. Leave `part2` returning `NOT_IMPLEMENTED`.
- Verification: `uv run advent-of-code-check 1 --examples` → example1 p1 = 186276; then `uv run advent-of-code-check 1`; `uv run advent-of-code-lint days/day01/solution`.

## Part 2
- Task: same input; find the 3 IDs that occur LEAST often; answer = product of those 3 IDs (IDs, not counts).
- What scaled up (×?): nothing (×1). Same 1975 ints, 500 distinct.
- Naive cost (ops / extrapolated time): Counter + sort of 500 entries, ~1e4 ops, instant.
- Escape route: none needed.
- Ties: example counts 55×1, 45×2, 78×3, then 76×4 → tie-free. Real input bottom: 318×1, 372×1, 374×2, next ones ×3 → the 3rd/4th boundary (2 vs 3) is tie-free; order within the picked 3 doesn't matter for a product. No tie-break rule needed.
- Target complexity / est. ops (< 60s hard limit): O(n + d log d), ~1e4 ops.
- File structure changes: none; stays in `solution/solve.py`, reusing `count_ids`, `PICK_COUNT` and the "fewer than PICK_COUNT distinct" `ValueError` helper from part 1.
- Algorithm (numbered steps):
  1. `id_counts = count_ids(puzzle)`; apply the same distinct-count check as part 1.
  2. `least_common = id_counts.most_common()[-PICK_COUNT:]` (or `heapq.nsmallest(PICK_COUNT, id_counts.items(), key=count)`; either is fine — use a named key function, not a lambda over index, if lint objects).
  3. Return `math.prod(id_value for id_value, _ in least_common)`.
  4. Optional tidy (separate step, only while green): extract `product_of_ids(pairs: Iterable[tuple[int, int]]) -> int` shared by part1/part2.
- Edge cases / traps: multiply IDs, not counts; don't take `most_common(3)` by mistake.
- Verification: `uv run advent-of-code-check 1 --examples` → example1 p2 = 193050; then `uv run advent-of-code-check 1`; `uv run advent-of-code-lint days/day01/solution`. `--diff` vs brute2: no (trivial). Scale command: none (no size parameter).

## Test plan
Code under test: `days/day01/solution/solve.py` (`parse`, `count_ids`, `ranked_ids`, `part1`, `part2`) and
`constants.py` (`PICK_COUNT = 3`). Import them absolutely: `from days.day01.solution.solve import ...`,
`from days.day01.solution.constants import PICK_COUNT`. Facts the cases rely on:
- `parse` uses `lib.parsing.lines` (`text.strip("\n").split("\n")`) then `int(line)`; so `""` → `int("")` raises
  `ValueError`; a trailing newline is fine; any non-integer line raises `ValueError` (the only documented exception).
- `ranked_ids` orders by count descending; equal counts keep first-insertion order (`Counter.most_common`). All
  hand-made inputs below are tie-free at every boundary so results don't depend on that.
- Real answers in `answers.json` are strings, example answers are ints: compare `str(partN(...)) == str(expected)`.
- The only branch is `len(counts) < pick_count` in `ranked_ids`: covered by unit U5, functional F5/F6
  (raise side) and every other case (pass side).

### smoke — `tests/test_smoke.py` (2 cases)
- S1: `import days.day01.solution.solve as solve`; assert `callable(solve.parse)`, `callable(solve.part1)`,
  `callable(solve.part2)`; `PICK_COUNT == 3`.
- S2: `parse("5\n")` returns `(5,)`; `isinstance(result, tuple)` and every element `isinstance(_, int)`.

### unit — `tests/test_unit.py` (11 cases)
- U1 `parse("57\n57\n55\n")` → `(57, 57, 55)` (order preserved, duplicates kept).
- U2 `parse("1\n2\n3")` (no trailing newline) → `(1, 2, 3)`.
- U3 `parse("1\n2\n\n")` (extra trailing blank lines) → `(1, 2)`.
- U4 `parse("12\nab\n")` raises `ValueError`.
- U5 `ranked_ids(Counter({7: 1, 8: 2}), 3)` raises `ValueError`; `match="2 distinct"` (message has the distinct
  count and `"at least 3"`).
- U6 `count_ids((4, 4, 9))` → `Counter({4: 2, 9: 1})`.
- U7 `count_ids(())` → `Counter()` (empty).
- U8 `ranked_ids(Counter({10: 1, 20: 3, 30: 2}), 3)` → `(20, 30, 10)`.
- U9 `ranked_ids(Counter({1: 5, 2: 4, 3: 3, 4: 2}), 3)` → `(1, 2, 3, 4)` (returns ALL ids, not just pick_count).
- U10 `ranked_ids(Counter({1: 1, 2: 2, 3: 3}), 3)` → `(3, 2, 1)` (boundary: exactly pick_count distinct is allowed).
- U11 `ranked_ids(Counter({5: 1}), 1)` → `(5,)` (pick_count parameter honoured, not hard-coded 3).

### functional — `tests/test_functional.py` (6 cases, all via `parse` text → `part1` / `part2`)
- F1 text `"2\n2\n2\n3\n3\n5\n"` (counts 2×3, 3×2, 5×1): `part1` → `30`, `part2` → `30` (only 3 distinct: both
  pick the same set).
- F2 text `"2\n2\n2\n2\n3\n3\n3\n5\n5\n7\n"` (2×4, 3×3, 5×2, 7×1): `part1` → `2*3*5 = 30`; `part2` → `3*5*7 = 105`.
- F3 multiply IDs, not counts: text `"10\n10\n10\n20\n20\n30\n40\n40\n40\n40\n"` (40×4, 10×3, 20×2, 30×1):
  `part1` → `40*10*20 = 8000` (counts product would be 24); `part2` → `10*20*30 = 6000`.
- F4 order independence by hand: text `"7\n5\n7\n3\n7\n5\n"` (7×3, 5×2, 3×1) → `part1` = `part2` = `105`.
- F5 `part1(parse("1\n1\n2\n"))` raises `ValueError` (2 distinct < 3).
- F6 `part2(parse("9\n"))` raises `ValueError` (1 distinct).

### acceptance — `tests/test_acceptance.py` (2 cases, parametrize over part)
- For every file name in `day_files.answers()` that starts with `"example"` and every part key `"p1"`/`"p2"`
  present: `text = day_files.text(name)`; `str(PARTS[part](parse(text))) == str(expected)` where
  `PARTS = {"p1": part1, "p2": part2}`. Currently: example1 p1, example1 p2. Never hard-code the numbers.

### property — `tests/test_property.py` (4 cases, hypothesis)
Strategy `distinct_counts`: `st.lists(st.integers(1, 999), min_size=3, max_size=8, unique=True)` for ids paired
with `st.permutations` of `range(1, len(ids)+1)` as counts (all counts distinct → tie-free). Build the id tuple as
each id repeated its count, then shuffle with `st.randoms()` (or `st.permutations` of the built list).
- P1 agreement with brute force (`max_examples=50`): brute = sort ids by count descending, product of the first
  3 → equals `part1(ids_tuple)`; product of the last 3 → equals `part2(ids_tuple)`.
- P2 order independence (`max_examples=50`): `part1`/`part2` of the tuple equal those of `tuple(reversed(...))`
  and of a shuffled permutation.
- P3 round trip (`max_examples=50`): `ids = st.lists(st.integers(-10**6, 10**6), min_size=1, max_size=30)`;
  `parse("\n".join(map(str, ids)) + "\n") == tuple(ids)`.
- P4 `ranked_ids` invariants (`max_examples=50`, same `distinct_counts` strategy): result is a permutation of the
  distinct ids and counts along the result are non-increasing; `sum(count_ids(t).values()) == len(t)`.

### fuzz — `tests/test_fuzz.py` (2 cases)
- Z1 `st.text(max_size=40)` (`max_examples=50`): `parse(text)` either raises `ValueError` or returns a `tuple`
  whose items are all `int`; any other exception fails the test.
- Z2 `st.lists(st.integers(1, 999), max_size=10)` as text (`max_examples=50`): `part1(parse(text))` and
  `part2(...)` either raise `ValueError` (when fewer than 3 distinct ids, or empty text) or return an `int`;
  assert `ValueError` is raised exactly when `len(set(ids)) < 3`.

### regression — `tests/test_regression.py` (2 cases)
- No rejected answers in `attempts.json` (all six entries `"right"`), so no "must not return" cases.
- R1/R2: `expected = day_files.answers()["input.txt"]`; `str(part1(parse(day_files.text("input.txt")))) ==
  expected["p1"]` and same for `p2`. Skips on CI (private file).

### performance — not needed (both parts 0.00s, O(n) on 1975 lines).
### component — not applicable: the solution is one module (solve.py), covered end to end by the functional tests.
### contract — not applicable (no declared pre/post-conditions beyond U5's `ValueError`).
