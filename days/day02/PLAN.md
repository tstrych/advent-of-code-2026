# Day 02 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## File structure
- `solution.py` only (tiny day): `parse`, `part1`, `part2` plus the small helpers below.

## Part 1
- Task: an infinite track repeats the 6 colours `r o y g b v` (positions 0..5, then 6 = `r` again, …).
  The robot starts ON a red waypoint (colour index 0). The program is a string of colour letters; for each
  letter the robot moves forward to the NEXT waypoint of that colour (strictly ahead, never staying put,
  so the same colour as the current one costs 6). Answer = total distance travelled.
- Distance formula from colour index `here` to colour index `target`:
  `(target - here - 1) % CYCLE_LENGTH + 1` → always in 1..6 (same colour → 6). After the move `here = target`.
- Examples (all in `answers.json`): `obbvb` → 1+3+6+1+5 = 16; `roygbv` → 6+1+1+1+1+1 = 11;
  `vbgyor` → 5·6 = 30; `vvvvvv` → 5+6·5 = 35.
- Input size (from peek): one line, 997 chars, charset `b g o r v` (no `y` in the real input — irrelevant
  for part 1). Trailing newline present.
- Parse format → types:
  - `class Colour(Enum)` with members `RED = "r"`, `ORANGE = "o"`, `YELLOW = "y"`, `GREEN = "g"`,
    `BLUE = "b"`, `VIOLET = "v"` — declared in that order; colour index = position in
    `COLOUR_ORDER: tuple[Colour, ...] = tuple(Colour)`.
  - `type Program = tuple[Colour, ...]`; `type Puzzle = Program`.
  - `parse(text) -> Puzzle`: `text.strip()`, map each char via `Colour(char)`. An unknown char must raise
    `ValueError` naming the char and the allowed letters "roygbv" (wrap the Enum lookup: catch
    `ValueError` specifically and re-raise with that message; or check membership first).
- Constants: `CYCLE_LENGTH = len(Colour)` (6), `START = Colour.RED`.
- Algorithm:
  1. `colour_index(colour: Colour) -> int`: `COLOUR_ORDER.index(colour)`.
  2. `step_distance(here: Colour, target: Colour) -> int`: formula above.
  3. `travel_distance(program: Program, start: Colour) -> int`: pair each target with its predecessor
     (`itertools.pairwise((start, *program))`), sum `step_distance` over the pairs. No mutation.
  4. `part1(puzzle) -> int` = `travel_distance(puzzle, START)`.
  5. `part2` returns `None` for now.
- Target complexity / est. ops: O(n), n ≈ 1000 → ~1e3 ops, < 1 ms.
- Edge cases / traps: same colour as current position costs 6, not 0; the start is red, so a leading `r`
  costs 6; strip the trailing newline before mapping; empty program → 0.
- Verify: `uv run aoc-check 2 --examples` (ex1..ex4 p1 = 16, 11, 30, 35), then `uv run aoc-check 2`,
  `uv run aoc-lint days/day02`.

## Part 2
- Task: reorder the SAME multiset of colours greedily: at every move, from the colours still unused, take
  the one giving the LONGEST step from the current colour (step formula as in part 1). Answer = total
  distance of that greedy order, starting at red.
- Key fact: from colour index `here`, distances 6,5,4,3,2,1 belong to target indices
  `here, here-1, here-2, …, here-5` (mod 6) — each distance maps to exactly one colour, so there are no ties
  and the greedy order is unique.
- What scaled up (×?): nothing; same n ≈ 1000.
- Naive cost: literally trying all orderings is impossible, but it isn't asked — the greedy rule is the spec.
  Greedy with colour counts: n moves × ≤ 6 candidates ≈ 6e3 ops.
- Escape route: none needed; count per colour instead of scanning the program.
- Target complexity / est. ops: O(6·n) ≈ 6e3, < 1 ms.
- File structure changes: none; add to `solution.py`.
- Algorithm (numbered steps):
  1. `preference_order(here: Colour) -> tuple[Colour, ...]`: `tuple(COLOUR_ORDER[(colour_index(here) - offset)
     % CYCLE_LENGTH] for offset in range(CYCLE_LENGTH))` — best (distance 6) first, worst (distance 1) last.
  2. `greedy_order(program: Program, start: Colour) -> Program`: `remaining = Counter(program)` (local copy, the
     argument is not mutated); `here = start`; repeat `len(program)` times: `target = next(c for c in
     preference_order(here) if remaining[c] > 0)`, decrement `remaining[target]`, append target, `here = target`.
     Return the tuple. Keep it ≤ 20 lines; extracting `best_available(here, remaining) -> Colour` is fine.
  3. `part2(puzzle) -> int` = `travel_distance(greedy_order(puzzle, START), START)` (reuse part 1).
- Edge cases: empty program → 0; colours absent from input (real input has no `y`) simply never chosen;
  first move from red prefers `r` (6), then `v` (5).
- Verification: examples ex1..ex8 p2 = 25, 31, 31, 35, 32, 33, 55, 103 (ex5..ex8 are the puzzle's part 2
  examples; their p1 = 16, 21, 37, 23). `--diff`/brute2: no (greedy is the definition, nothing to brute).
  No size parameter → no `aoc-scale`. Then `uv run aoc-check 2`, `uv run aoc-lint days/day02`.
