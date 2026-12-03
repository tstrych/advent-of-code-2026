# Day 01 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution.py`: entry point; `parse`, `part1`, `part2` only wire the modules below together.
- `<module>.py`: <single responsibility, public functions/types with signatures>
- (Keep it to `solution.py` alone when the day is small; split when a file would mix responsibilities.)

## Part 1
- Task: input is one integer ID per line. Find the 3 IDs that occur most often; answer = product of those
  3 ID values (the IDs themselves, NOT their counts). Example: counts 57×6, 43×5, 76×4, 78×3, 45×2, 55×1
  → 57·43·76 = 186276.
- File structure: `solution.py` only (tiny day).
- Input size (from peek): 1975 lines, each a 3-digit int 100..999 (≤ 900 distinct IDs).
- Parse format → types: `type Puzzle = tuple[int, ...]`; `parse(text) -> Puzzle` = `tuple(ints(text))`
  using `ints` from `lib.aoc` (blank lines/trailing newline are ignored by `ints`).
- Target complexity / est. ops: O(n) counting + O(k log k) over distinct IDs, ~2e3 ops.
- Constants: `TOP_COUNT = 3`.
- Algorithm:
  1. `most_common_ids(ids: Puzzle, how_many: int) -> tuple[int, ...]`: `Counter(ids).most_common()`;
     take the first `how_many` IDs. If `len(ranked) > how_many` and the count at index `how_many - 1`
     equals the count at index `how_many`, raise `ValueError` naming both IDs and the shared count
     ("ambiguous top-N: tie between ..."). Also raise `ValueError` if fewer than `how_many` distinct IDs.
  2. `part1(puzzle) -> Answer` = `math.prod(most_common_ids(puzzle, TOP_COUNT))`.
- Edge cases / traps: product of ID values, not counts; ties at the 3rd/4th boundary would make the answer
  ambiguous (not checked on the real input yet → the ValueError above will reveal it); ties *within*
  the top 3 don't matter (product is order-independent).
- Verify: `uv run aoc-check 1 --examples` → ex1.p1 = 186276; then `uv run aoc-check 1`; `uv run aoc-lint days/day01`.

## Part 2
- Task: same input. Find the 3 IDs that occur LEAST often; answer = product of those 3 ID values (IDs, not
  counts). Example: counts 55×1, 45×2, 78×3, 76×4, 43×5, 57×6 → 55·45·78 = 193050.
- What scaled up (×?): nothing; only the ranking direction flips.
- Naive cost (ops / extrapolated time): O(n + k log k), n = 1975, k ≤ 900 → ~1e4 ops, < 1 ms.
- Escape route: none needed.
- Target complexity / est. ops (< 60s hard limit): O(n + k log k), ~1e4 ops.
- File structure changes: none; stays in `solution.py`. Two separate steps (Tidy First):
  - **Step A (structural, checks must stay green):** extract the tie/size validation out of
    `most_common_ids` into
    `pick_ranked(ranked: Sequence[tuple[int, int]], how_many: int, label: str) -> tuple[int, ...]`
    where `ranked` is `(id, count)` pairs already ordered best-first and `label` is `"top"` / `"bottom"`
    (used in the error message `"ambiguous {label}-{how_many}: tie between A and B at count C, ..."`).
    It contains exactly the current checks (fewer than `how_many` distinct → ValueError; count at index
    `how_many-1` == count at index `how_many` → ValueError) and returns the first `how_many` IDs.
    `most_common_ids` becomes `return pick_ranked(Counter(ids).most_common(), how_many, "top")`.
    Run `aoc-check 1` + `aoc-lint days/day01`: p1 still 26547168 / clean.
  - **Step B (behavioural):** add `least_common_ids` and `part2`.
- Algorithm:
  1. `least_common_ids(ids: Puzzle, how_many: int) -> tuple[int, ...]`:
     `ranked = sorted(Counter(ids).items(), key=itemgetter(1))` (ascending count; `operator.itemgetter`),
     return `pick_ranked(ranked, how_many, "bottom")`.
  2. `part2(puzzle) -> Answer` = `math.prod(least_common_ids(puzzle, TOP_COUNT))` (reuse `TOP_COUNT = 3`;
     rename is not needed — it is "how many IDs to pick").
- Edge cases / traps: product of ID values, not counts. Ties at the 3rd/4th boundary are much more likely
  at the low end (many IDs could occur once) — the `ValueError` will expose it; if it fires on the real
  input, reply STUCK quoting the error (do not pick an arbitrary tie-break). Ties within the bottom 3 don't
  matter. IDs that never appear are not "least common" — only IDs present in the list count.
- Verification: example ex1.p2 = 193050 via `uv run aoc-check 1 --examples`, then `uv run aoc-check 1`,
  `uv run aoc-lint days/day01`. `--diff` vs brute2: no (trivial). Scale command: none (no size parameter).
