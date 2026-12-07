# Day 04 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Problem (Part 1, restated)
Each input line is a barcode: a string over `r o y g b v` plus `?` (unknown, matches anything).
A printer repeats an instruction string of length `p` cyclically and truncates to the barcode's length `n`.
For each barcode find the **smallest period p ≥ 1** such that some string of length `p` repeated reproduces
all known characters; the answer is the sum of those minimal periods over all lines.
Equivalently: `p` is valid iff for every residue `r` in `0..p-1`, all **known** (non-`?`) characters at
positions `r, r+p, r+2p, …` are the same letter. `p = n` is always valid, so the minimum exists.

## File structure
- `solution/constants.py`: `UNKNOWN_COLOR: Final = "?"`.
- `solution/period.py`: period logic.
  - `def fits_period(barcode: str, period: int) -> bool`
  - `def shortest_period(barcode: str) -> int`
- `solution/test_period.py`: pytest for `period.py`, written **before** `period.py`.
- `solution/solve.py`: `parse` (unchanged: `lines(text)`), `part1` = `sum(shortest_period(b) for b in puzzle)`.

## Part 1
- Input size (from peek): 4007 lines, length 2..8, charset `?bgorvy` (~55% `?`). No blank lines inside.
- Parse format → types: `type Puzzle = list[str]` via `lib.parsing.lines` (already in `solve.py`). One string per line.
- Target complexity / est. ops: O(n²) per line, n ≤ 8 → ~64 char checks × 4007 lines ≈ 2.6e5 ops; instant.
- Algorithm:
  1. `fits_period(barcode, period)`: for each `start in range(period)`, take `barcode[start::period]`,
     drop `UNKNOWN_COLOR` characters, put the rest in a set; if any set has more than one letter return False;
     else True.
  2. `shortest_period(barcode)`: return the first `period` in `range(1, len(barcode) + 1)` with
     `fits_period(barcode, period)`. If none (impossible for non-empty input) / `barcode` is empty, raise
     `ValueError(f"no period fits barcode {barcode!r}")`.
  3. `part1(puzzle)`: `sum(shortest_period(barcode) for barcode in puzzle)`.
- Unit tests (`test_period.py`), from the puzzle text:
  `shortest_period`: `"rgbrgbrgbr"`→3, `"?rv"`→2, `"o??v???y"`→5, `"??bg?v??"`→4, `"??b?????"`→1, `"???"`→1;
  `fits_period("?rv", 1)` is False, `fits_period("?rv", 2)` is True; `shortest_period("")` raises `ValueError`.
- Verification: `advent-of-code-check 4 --examples` → example1 p1 = 16.
- Edge cases / traps:
  - All-`?` line → 1 (not 0). Single known letter amid `?` → 1.
  - The period need **not** divide `n` (`rgbrgbrgbr`, n=10, p=3): just use slicing `barcode[start::period]`.
  - Do not strip/alter lines beyond `lines()`; `?` is a wildcard, never a colour.

## Part 2
- What scaled up (×?): all lines are concatenated (newlines removed) into ONE barcode; length 20000
  (vs ≤ 8), 6854 known characters. Same question: shortest period of that one string.
- Naive cost (ops / extrapolated time): worst case Σ_p O(n) = O(n·P); measured with `advent-of-code-explore-input 4`
  using exactly Part 1's `shortest_period` (slices + set, early return on first conflicting residue):
  answer period found in **0.00 s**. Wrong periods fail on an early residue, so the scan is cheap.
- Escape route: none needed; reuse Part 1's `shortest_period` unchanged. (Fallback only if it were slow:
  FFT difference sets per colour pair + divisor sieve, O(n log n) — NOT to be implemented.)
- Target complexity / est. ops (< 60s hard limit): O(n·P) worst ≈ 3e7 C-level char ops, measured ≈ 0 s.
- File structure changes: none. `solve.py` gains only `part2`; `period.py` unchanged.
- Algorithm (numbered steps):
  1. `part2(puzzle: Puzzle) -> Answer`: `barcode = "".join(puzzle)` (each line from `lines()` already has
     no newline / surrounding whitespace).
  2. `return shortest_period(barcode)`.
- Edge cases: lines must be joined with the empty string (no separator); blank lines (none in input)
  would contribute nothing anyway.
- Unit test (add to `test_period.py` or a `test_solve.py`): `part2(parse(example2 text)) == 16`; joined example
  `"rro???g?g?????r???????g???yy?v?o???vb?g???y??v?or????r?o????????r??v?r"` → `shortest_period` = 16.
- Verification: `advent-of-code-check 4 --examples` → example2 p2 = 16 (example1 has no p2 expectation) · `--diff` vs
  brute2: no (part 2 is the same function as part 1, already unit-tested) · scale command: none (no
  size/steps parameter).

## Test plan
All files live in `days/day04/tests/`. Imports: `from days.day04.solution import solve`,
`from days.day04.solution.period import fits_period, shortest_period`,
`from days.day04.solution.constants import UNKNOWN_COLOR`. Existing `solution/test_period.py` /
`solution/test_solve.py` stay as they are.

### smoke — `tests/test_smoke.py`
1. `test_examples_run_fast`: `seconds = day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})`
   (day 4) → every value `< 1.0` (example1 runs p1, example2 runs p2).

### unit — `tests/test_unit.py`
`fits_period`:
1. `fits_period("?rv", 1)` → `False` (residue 0 holds `r` and `v`: covers the `False` branch of `all`).
2. `fits_period("?rv", 2)` → `True`.
3. `fits_period("rgbrgbrgbr", 3)` → `True` (period does not divide n=10).
4. `fits_period("rgbrgbrgbr", 2)` → `False`.
5. `fits_period("???", 1)` → `True` (all unknown: set empty after removing `?`).
6. `fits_period("rr", 5)` → `True` (period > length: empty slices count as single-coloured).
`shortest_period` (puzzle cases + edges):
7. `"rgbrgbrgbr"`→3, `"?rv"`→2, `"o??v???y"`→5, `"??bg?v??"`→4, `"??b?????"`→1, `"???"`→1 (parametrized).
8. `"r"` → 1; `"rv"` → 2 (only `p = n` fits; loop runs to its last value).
9. `shortest_period("")` raises `ValueError` whose message contains `"''"` — the **only** case covering the
   `raise` line in `period.py`.

### functional — `tests/test_functional.py`
1. `solve.part1(solve.parse("r\n"))` → 1.
2. `solve.part1(solve.parse("rv\n??\nrgr\n"))` → 2 + 1 + 2 = 5.
3. `solve.part2(solve.parse("rv\nrv\n"))` → 2 (joined `"rvrv"`).
4. `solve.part2(solve.parse("r?\n?v\n"))` → 2 (joined `"r??v"`: p=1 fails r/v; p=2 residues `r?`,`?v` ok).
5. `solve.part1(solve.parse("rv\n\nrr\n"))` raises `ValueError` (blank inner line → empty barcode).
6. `solve.parse("ab\ncd\n\n")` → `["ab", "cd"]` (trailing blank lines dropped, no stripping inside).

### acceptance — nothing to plan
`output/answers.json` already holds `example1.txt` p1 = 16 and `example2.txt` p2 = 16; `tests/test_days.py` checks them.

### property — `tests/test_property.py`
Strategy `barcodes = st.text(alphabet="roygbv?", min_size=1, max_size=10)`; `max_examples=50` each.
1. `1 <= shortest_period(b) <= len(b)`.
2. `fits_period(b, shortest_period(b))` is True and `fits_period(b, p)` is False for every `1 <= p < shortest_period(b)`.
3. Brute force agreement: `shortest_period(b)` equals the smallest `p` for which some
   `instruction in itertools.product("roygbv", repeat=p)` (only for `len(b) <= 6`, use `assume`) satisfies
   `all(c == UNKNOWN_COLOR or c == instruction[i % p] for i, c in enumerate(b))`.
4. Masking monotonicity: replacing any one character of `b` (index from `st.data()`) with `UNKNOWN_COLOR`
   never increases `shortest_period`.
5. Repetition: for `seed = st.text(alphabet="roygbv", min_size=1, max_size=4)` and `k in 1..4`,
   `shortest_period(seed) <= shortest_period(seed * k) <= len(seed)`, and equal to `shortest_period(seed)`
   when that period divides `len(seed)` (a whole number of repeats). Not always equal: `"bgb"` has period 2,
   `"bgbbgb"` period 3, because the seam puts two `b` side by side.
6. `part1` order independence: for `st.lists(barcodes, min_size=1, max_size=6)`, `part1(lines)` ==
   `part1(list(reversed(lines)))` == `sum(shortest_period(b) for b in lines)`.

### fuzz — `tests/test_fuzz.py`
1. `st.text(max_size=60)` → `solve.parse(text)` returns a `list` of `str` with no `"\n"` in any element,
   never raises; `max_examples=50`.
2. `st.text(alphabet="roygbv?\n", max_size=60)` → `solve.part1(solve.parse(text))` either returns an `int`
   ≥ 0 or raises `ValueError` (documented: blank line / empty input → empty barcode); nothing else;
   `max_examples=50`.

### component — not applicable: solve.py only wires `period.py`, the single module with logic
### regression — not applicable: attempts.json has no rejected answers (both parts right first try)
### performance — not applicable: both parts measured 0.01 s / 0.00 s, no slow-prone part
### contract — `tests/test_contract.py`
- `shortest_period` in `period.py` gets `@deal.post(is_positive_period)` only, with the named predicate in
  `period.py`: `def is_positive_period(period: int) -> bool: return period >= 1`. No `@deal.pre`: the
  documented empty-input error stays `ValueError` (unit 9, functional 5 unchanged).
- Cases:
  1. Every line of example1 (`"rgbrgbrgbr"`, …, `"???"`) and the joined example2 string run without
     contract error (results as in unit case 7 / Part 2: 16).
  2. `is_positive_period(1)` is True, `is_positive_period(0)` is False.
  3. Post-violation: the test defines `def zero_period(barcode: str) -> int: return 0`, wraps it as
     `deal.post(is_positive_period)(zero_period)`; calling the wrapped function with `"r"` raises
     `deal.PostContractError`.

### Coverage map
- `period._single_colored` both outcomes: unit 1 (False), 2 (True).
- `shortest_period` loop return: unit 7; loop exhausted + `raise`: unit 9 only (functional 5 also reaches it via solve).
- `is_positive_period`: contract 1 (every call) and contract 2.
- `solve.parse/part1/part2`: functional 1–4, smoke.
