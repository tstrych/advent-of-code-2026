# Day 01 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution/solve.py` only (tiny day). `explore.py` is planner analysis; leave it alone.

## Part 1
- Task: input is a list of integer IDs, one per line. Find the 3 IDs that occur most often; answer = product of those 3 IDs (the IDs themselves, not their counts).
- Input size (from peek): 1975 lines, each a 3-digit int (100..999), 500 distinct IDs. Real input top counts: 7, 6, 6, then 5 → no tie at rank 3 boundary (example also tie-free: 57×6, 43×5, 76×4).
- Parse format → types: `type Puzzle = tuple[int, ...]`; `parse(text)` = `tuple(int(line) for line in lines(text))` (`lines` from `lib.aoc`).
- Target complexity / est. ops: O(n log n), ~1e4 ops, instant.
- Algorithm:
  1. Module constant `PICK_COUNT = 3`.
  2. `count_ids(ids: Puzzle) -> Counter[int]` — `collections.Counter(ids)`.
  3. `part1(puzzle) -> int`: `most_common = count_ids(puzzle).most_common(PICK_COUNT)`; return `math.prod(id_value for id_value, _ in most_common)`.
  4. If fewer than `PICK_COUNT` distinct IDs, raise `ValueError` with the distinct count in the message (via a small helper so part2 can reuse it).
- Edge cases / traps: multiply IDs, not counts. No ties at the boundary in either input, so no tie-break rule needed. Leave `part2` returning `NOT_IMPLEMENTED`.
- Verification: `uv run aoc-check 1 --examples` → example1 p1 = 186276; then `uv run aoc-check 1`; `uv run aoc-lint days/day01/solution`.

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
- Verification: `uv run aoc-check 1 --examples` → example1 p2 = 193050; then `uv run aoc-check 1`; `uv run aoc-lint days/day01/solution`. `--diff` vs brute2: no (trivial). Scale command: none (no size parameter).
