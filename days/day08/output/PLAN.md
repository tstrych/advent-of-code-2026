# Day 08 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Vocabulary
- `seed`: the starting string of lowercase letters (first input line); not: start string, base.
- `step`: one extension round, numbered `step = 1, 2, 3, …`; step N appends N letters.
- `letters`: the growing string (a `list[str]` while extending); not: text, buffer, word.
- `stretch`: the N letters at 1-based positions N .. 2N-1 that step N copies, appended in reverse order.
- `position`: a 0-based index into `letters` (code is 0-based; the input's start is 1-based).
- `start`: the 1-based "Password start" from the input.
- `size`: the "Password length" from the input (number of letters in the password); not: length, count.
- `password`: the `size` letters beginning at 1-based `start`, i.e. 0-based positions `start-1 .. start-1+size-1`.
- `spec`: the parsed `PasswordSpec` (seed, start, size) in `spec.py`.
- `seed_size`: the number of letters in the seed (`len(seed)`); `size` alone is always the password's.
- `label`: the name before `: ` on an input line (`Seed`, `Password start`, `Password length`).
- `source`: the earlier position a copied letter came from (used by the brute reference only in part 1; by both
  `part2` and `brute2` in part 2).
- `offset`: the constant `START_OFFSET = 100_000_000_000_000` part 2 adds to `start`; not: shift, delta.
- `block`: the N letters step N appends; its first position (0-based) is `before = len(seed) + (N-1)*N // 2`.
- `hop`: one move from a position in a block to its `source`; tracing repeats hops until the position is in the seed.

## File structure
- `solution/constants.py`: `SEED_LABEL = "Seed"`, `START_LABEL = "Password start"`, `SIZE_LABEL = "Password length"`,
  `LETTERS = "abcdefghijklmnopqrstuvwxyz"` (for `gen`), plus the `gen` ranges as named constants.
- `solution/spec.py`: `PasswordSpec` frozen dataclass and `parse_password_spec(text) -> PasswordSpec`.
- `solution/extension.py`: `extend(seed: str, minimum: int) -> str` (forward simulation).
- `solution/tracing.py`: `trace_letter(seed: str, position: int) -> str` (backward resolution, used by `brute1`).
- `solution/solve.py`: `parse`, `part1`, `part2`, `brute1`, `gen` wiring only.
- Tests first: `solution/test_spec.py`, `solution/test_extension.py`, `solution/test_tracing.py`.

## Part 1
- Input size: 3 lines. Real input: seed of 8 letters, start 1680, size 16 → needs ≈ 1695 letters ≈ 58 steps.
- Parse format: exactly three `Label: value` lines:
  ```
  Seed: abcde
  Password start: 60
  Password length: 8
  ```
  → `@dataclass(frozen=True) class PasswordSpec: seed: str; start: int; size: int`; `type Puzzle = PasswordSpec`.
  `parse_password_spec`: split each non-empty line on the first `": "` into label/value, build a `dict[str, str]`,
  then read `SEED_LABEL` (str), `START_LABEL` (int), `SIZE_LABEL` (int). Missing label → `ValueError` naming the
  label and the labels found. Seed not all lowercase letters, or start < 1, or size < 1 → `ValueError` with the value.
- Target complexity: O(total letters) = O(start + size) ≈ 2e3 ops. Trivial.
- Algorithm (`part1`):
  1. `letters = extend(puzzle.seed, puzzle.start - 1 + puzzle.size)`.
  2. Return `letters[puzzle.start - 1 : puzzle.start - 1 + puzzle.size]` (a `str`).
- `extend(seed, minimum)`:
  1. `letters = list(seed)`, `step = 1`.
  2. While `len(letters) < minimum`: the stretch is `letters[step - 1 : 2 * step - 1]`; if
     `2 * step - 1 > len(letters)` raise `ValueError` (seed too short for step N: message names the step and length);
     append `reversed(stretch)` to `letters`; `step += 1`.
  3. Return `"".join(letters)`.
  Note: extension stops only once the whole password is present; the extra letters of the last step don't matter.
- Hand-checked example: seed `abcde` after steps 1–3 is `abcdeacbedc`; after step 10 it has 60 letters ending in `d`,
  step 11 appends `ceacbedeacc`; start 60, size 8 → `dceacbed`.
- `brute1` (independent method, backward resolution) via `trace_letter(seed, position)`:
  1. If `position < len(seed)`: return `seed[position]`.
  2. Else find the step N whose appended block contains `position`: with `before = len(seed) + (N-1)*N // 2`,
     need `before <= position < before + N` (walk N = 1, 2, … accumulating; fine for small inputs).
  3. `offset = position - before` (0..N-1); the source is `(2 * N - 2) - offset` (0-based; the stretch is
     0-based positions N-1 .. 2N-2, copied reversed). If source ≥ `before` raise `ValueError` (seed too short).
  4. Loop with `position = source` (iterative, not recursive) until step 1 applies.
  `brute1(puzzle)` = `"".join(trace_letter(puzzle.seed, puzzle.start - 1 + k) for k in range(puzzle.size))`.
- `gen(rng)`: seed of `rng.randint(2, 6)` letters from `LETTERS[:5]`, start `rng.randint(1, 80)`, size
  `rng.randint(1, 10)`, rendered in the three-line format above.
- Edge cases / traps: start is 1-based (example proves it: the 60th letter is the last letter after step 10);
  step N's stretch starts at the Nth letter (1-based); the copy is reversed; a 1-letter seed cannot do step 2
  (needs 3 letters, has 2) → `ValueError`, seeds ≥ 2 letters always work. Answer is a string.
- Verification: `advent-of-code-check 8 --examples` (expects `dceacbed`), `advent-of-code-check 8 --diff`.

## Part 2
- What scaled up (×?): the password position. Part 2 reads the password at `start + offset` (offset = 1e14), same
  seed and size. Example: start 60 → 100000000000060, answer `edebcaac`.
- Naive cost (ops / extrapolated time): forward extension needs 1e14 letters (impossible in memory or time);
  part 1's `trace_letter` walks steps 1, 2, … to find the block: ≈ sqrt(2e14) ≈ 1.4e7 iterations per letter ×
  16 letters ≈ 2.3e8 → too slow.
- Escape route (math): the block holding a position has a closed form. With `excess = position - len(seed)`
  (≥ 0), the step is `N = (1 + isqrt(1 + 8 * excess)) // 2` (largest N with `(N-1)*N//2 <= excess`; checked:
  excess 0→1, 1→2, 2→2, 3→3). Each hop maps a position ≈ N²/2 to a source ≤ 2N-2, i.e. roughly its square
  root, so a letter needs only a handful of hops (explore: ≤ 7 on the example, ≤ 6 on the real input).
- Target complexity / est. ops (< 60s hard limit): O(size · hops) ≈ 16 × 6 isqrt calls ≈ 1e2 ops. Instant.
- File structure changes (new modules, moved functions):
  - `solution/constants.py`: add `START_OFFSET = 100_000_000_000_000`.
  - `solution/tracing.py`: add `block_step(seed_size: int, position: int) -> int` (isqrt formula above) and
    `trace_fast(seed: str, position: int) -> str`. Rename nothing; `trace_letter` (walk version) stays for `brute1`.
  - Also in `solution/tracing.py` (no new module: the package is at the 8-module limit):
    `block_step_by_search(seed_size: int, position: int) -> int` (bisect, for `brute2`) and
    `trace_by_search(seed: str, position: int) -> str`.
  - Tests first: extend `solution/test_tracing.py` only.
  - `solution/solve.py`: add `part2`, `brute2`.
- Algorithm (numbered steps):
  1. `block_step(seed_size, position)`: requires `position >= seed_size` (else `ValueError` naming both);
     `excess = position - seed_size`; return `(1 + isqrt(1 + 8 * excess)) // 2` (`math.isqrt`, exact on big ints;
     never use float `sqrt`).
  2. `trace_fast(seed, position)`: while `position >= len(seed)`: `step = block_step(len(seed), position)`;
     `before = len(seed) + (step - 1) * step // 2`; `source = (2 * step - 2) - (position - before)`; if
     `source >= before` raise `ValueError` (seed too short; same message as part 1); `position = source`.
     Return `seed[position]`.
  3. `part2(puzzle)`: `first = puzzle.start - 1 + START_OFFSET`; return
     `"".join(trace_fast(puzzle.seed, first + index) for index in range(puzzle.size))`.
  4. `block_step_by_search(seed_size, position)`: binary search (`bisect.bisect_right` over `range(1, hi)` with
     `key=lambda step: seed_size + (step - 1) * step // 2`, or a manual low/high loop) for the largest step with
     `before(step) <= position`; `hi = 2 * isqrt(position) + 3` is a safe upper bound (a different method from step 1).
  5. `trace_by_search(seed, position)`: same hop loop as step 2 but with `block_step_by_search`.
  6. `brute2(puzzle)`: as step 3 with `trace_by_search`. `gen` is unchanged (part 2 always adds `START_OFFSET`, so
     every `--diff` case exercises positions ≈ 1e14).
- Edge cases / traps: the offset is added to the 1-based start, so 0-based first position is `start - 1 + 1e14`;
  letters of one password may lie in two different blocks (handled: each letter is traced independently); integer
  math only (floats lose precision at 1e14).
- Verified by the planner (a since-removed `explore.py`, closed-form tracing): example p1 `dceacbed`, example p2 `edebcaac`, real p1
  equals the accepted `cjnrskcjnpwnrwcj`, and tracing equals forward extension at all positions < 5000 for both the
  example and the real seed.
- Tests: `block_step` at excess 0, 1, 2, 3 → 1, 2, 2, 3 and `ValueError` below the seed; `trace_fast` equals
  `extend(seed, 2000)[position]` for every position < 2000 on seed `abcde`; `block_step_by_search` equals `block_step`
  for positions up to 10⁴ and at 1e14 + k.
- Verification: `advent-of-code-check 8 --examples` (expects `edebcaac`) · `--diff` vs brute2: yes ·
  scale command: none (no size/steps parameter; runtime is O(size · log log position)).

## Test plan
Shared literals (define once per file that needs them, named by the vocabulary):
- `EXAMPLE_TEXT = "Seed: abcde\nPassword start: 60\nPassword length: 8\n"` (the example; p1 `dceacbed`, p2 `edebcaac`).
- `EXAMPLE_SPEC = PasswordSpec("abcde", 60, 8)`.
- Hand-extended letters: seed `ab` → `aba` (step 1) → `abaab` (2) → `abaabbaa` (3) → `abaabbaaabba` (4);
  seed `abcde` → `abcdeacbedc` after step 3; `extend("abcde", 61)` has 71 letters, `[59:67] == "dceacbed"`, ends `eacc`.
- `seeds = st.text(alphabet="abcde", min_size=2, max_size=6)` (seeds of ≥ 2 letters never hit "seed too short").

### smoke — `tests/test_smoke.py`
1. `day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})` runs example1 (p1 and p2) end to
   end; assert the returned seconds `< 1.0`.

### unit — `tests/unit/` (one file per solution module; names avoid clashing with `solution/test_*.py`)
`tests/unit/test_spec_reading.py` (spec.py):
1. `read_labelled_texts("Seed: ab\nPassword start: 3\nPassword length: 4\n")` → `{"Seed": "ab", "Password start": "3", "Password length": "4"}`.
2. `read_labelled_texts("\nSeed: a: b\n")` → `{"Seed": "a: b"}` (outer blank lines dropped; split on the first `": "` only).
3. `read_labelled_texts("junk")` → `{"junk": ""}`; `read_labelled_texts("Seed: ab\nSeed: cd")` → `{"Seed": "cd"}` (last wins).
4. `require_label({"Seed": "ab"}, "Seed")` → `"ab"`; `require_label({"Seed": "ab"}, "Password start")` → `ValueError`
   matching `r"missing label 'Password start'; found \['Seed'\]"` (only direct case of the missing branch).
5. `require_positive("Password start", "1")` → `1`; `("Password start", "60")` → `60`; `("Password start", "0")` → `ValueError`
   matching `"Password start must be at least 1, got 0"`; `("Password length", "-3")` → matching `"got -3"`; `("Password length", "x")` → `ValueError`.
6. `require_seed("abcde")` → `"abcde"`; `require_seed("")` → `ValueError` matching `"seed must be lowercase letters, got ''"`
   (the empty arm); `require_seed("abC")` → matching `"got 'abC'"`; `require_seed("a1")` → `ValueError` (the letter arm).
7. `parse_password_spec(EXAMPLE_TEXT)` → `EXAMPLE_SPEC`; `parse_password_spec("Seed: ab\nPassword start: 3\n")` → `ValueError`
   matching `"missing label 'Password length'"`.
8. `random_text(random.Random(0))` splits into exactly 3 lines starting `"Seed: "`, `"Password start: "`, `"Password length: "`.

`tests/unit/test_extend.py` (extension.py):
9. `extend("abcde", 11)` → `"abcdeacbedc"`.
10. `extend("ab", 2)` → `"ab"` and `extend("ab", 0)` → `"ab"` (loop never entered).
11. `extend("ab", 6)` → `"abaabbaa"` (last step overshoots `minimum`); `extend("ab", 12)` → `"abaabbaaabba"`.
12. `extend("a", 3)` → `ValueError` matching `"seed too short for step 2: only 2 letters"`.
13. `len(extend("abcde", 60)) == 60` and it ends with `"d"`; `extend("abcde", 61)[59:67] == "dceacbed"`.

`tests/unit/test_hops.py` (tracing.py):
14. `step_of(5, p)` for `p = 5, 6, 7, 8, 10, 11` → `1, 2, 2, 3, 3, 4`.
15. `block_step(5, p)` for the same positions → same steps; `block_step(1, 1)` → `1`; `block_step(5, 4)` → `ValueError`
    matching `"position 4 lies inside the seed of size 5"`.
16. `block_step_by_search(5, p)` for the same positions → same steps; `block_step_by_search(5, 4)` → `ValueError` matching
    `"position 4 lies inside the seed of size 5"` (only case for this branch).
17. Big-int block boundary, `step = 10**7`, `before = 5 + (step - 1) * step // 2`: both `block_step(5, before)` and
    `block_step_by_search(5, before)` → `step`; at `before - 1` → `step - 1`.
18. `source_from_step(5, 5, 1)` → `0`; `(5, 6, 2)` → `2`; `(5, 7, 2)` → `1`; `(5, 10, 3)` → `2`;
    `source_from_step(1, 2, 2)` → `ValueError` matching `"seed too short: position 2 in step 2 copies unwritten 2"`.
19. `source_from_step(5, p, step_of(5, p))` for `p = 6, 8` → `2`, `4`.
20. `trace_with("abcde", 3, step_of)` → `"d"` (no hop); `trace_with("abcde", 6, block_step)` → `"c"`.
21. For each of `trace_letter`, `trace_fast`, `trace_by_search`: `"".join(f("abcde", p) for p in range(59, 67))` → `"dceacbed"`.
22. `trace_fast("a", 2)` and `trace_by_search("a", 2)` → `ValueError` matching `"seed too short"`.

`tests/unit/test_wiring.py` (solve.py):
23. `offset_positions(PasswordSpec("ab", 1, 3))` → `range(10**14, 10**14 + 3)`; `offset_positions(EXAMPLE_SPEC)` →
    `range(10**14 + 59, 10**14 + 67)`.
24. `brute1(EXAMPLE_SPEC)` → `"dceacbed"`; `brute2(EXAMPLE_SPEC)` → `"edebcaac"`.
25. `parse(gen(random.Random(1)))` is a `PasswordSpec` whose seed's letters are all in `"abcde"`.

### functional — `tests/test_functional.py` (literal text → `parse` → `part1` / `part2`, expected by hand)
1. `"Seed: ab\nPassword start: 3\nPassword length: 4\n"` → `part1` `"aabb"` (positions 2..5 of `abaabbaa`).
2. `"Seed: ab\nPassword start: 1\nPassword length: 2\n"` → `part1` `"ab"` (password inside the seed, no step).
3. `"Seed: abcde\nPassword start: 9\nPassword length: 3\n"` → `part1` `"edc"` (exactly step 3's block).
4. `"Seed: zz\nPassword start: 5\nPassword length: 4\n"` → `part1` `"zzzz"` and `part2` `"zzzz"` (uniform seed).
5. `"Seed: abcde\nPassword start: 60\nPassword length: 1\n"` → `part2` `"e"`; start 61, length 2 → `part2` `"de"` (slices of `edebcaac`).
6. `"\n\nPassword length: 2\nSeed: ab\nPassword start: 1\n\n"` → `part1` `"ab"` (label order free, outer blank lines dropped).
7. `"Seed: a\nPassword start: 1\nPassword length: 3\n"` → `part1` raises `ValueError` matching `"seed too short for step 2"`.
8. `"Seed: ab\nPassword start: 0\nPassword length: 2\n"` → `parse` raises `ValueError` matching `"Password start must be at least 1, got 0"`.

### acceptance — nothing to plan
`output/answers.json` already holds `example1.txt` p1 `dceacbed` and p2 `edebcaac`; `tests/test_days.py` checks them.

### property — `tests/test_property.py`
1. Differential: `n = st.integers(0, 2**32 - 1)`, `max_examples=30`; `spec = parse(gen(random.Random(n)))`;
   `part1(spec) == brute1(spec)` and `part2(spec) == brute2(spec)`; both have length `spec.size` and only letters of `spec.seed`.
2. Tracing agrees with extension: `seeds`, `position = st.integers(0, 400)`, `max_examples=50`;
   `trace_fast(seed, position) == extend(seed, position + 1)[position]`.
3. Two block finders agree and bracket: `seed_size = st.integers(1, 10)`, `excess = st.integers(0, 10**16)`, `max_examples=50`;
   `position = seed_size + excess`, `step = block_step(seed_size, position)`: `step == block_step_by_search(seed_size, position)`
   and `seed_size + (step - 1) * step // 2 <= position < seed_size + step * (step + 1) // 2`.
4. Extension is prefix-stable: `seeds`, `small = st.integers(0, 200)`, `large = st.integers(0, 200)`, `max_examples=50`;
   `extend(seed, max(small, large)).startswith(extend(seed, min(small, large)))`, `len(extend(seed, small)) >= small`,
   and `extend(seed, small).startswith(seed)`.
5. A hop goes strictly back: `seeds`, `position = st.integers(0, 10**15)` shifted by `len(seed)`, `max_examples=50`;
   `source = source_from_step(len(seed), position, block_step(len(seed), position))` satisfies `0 <= source < position`.
6. Round trip: `seeds`, `start = st.integers(1, 10**15)`, `size = st.integers(1, 50)`, `max_examples=50`;
   `parse(f"Seed: {seed}\nPassword start: {start}\nPassword length: {size}\n") == PasswordSpec(seed, start, size)`.

### fuzz — `tests/test_fuzz.py`
Documented: `parse` returns a `PasswordSpec` or raises `ValueError`; nothing else (no `KeyError`, `IndexError`, `TypeError`).
1. `st.text(alphabet="SedPaswordstarlngh:0123456789-abcXYZ \n", max_size=60)`, `max_examples=50`.
2. `st.text(max_size=40)` (any unicode), `max_examples=50`.
3. Line-shaped: `st.lists(st.tuples(st.sampled_from(["Seed", "Password start", "Password length", "Junk"]),
   st.sampled_from(["ab", "abcde", "", "0", "1", "-5", "60", "x", "aB"])).map(": ".join), max_size=5).map("\n".join)`,
   `max_examples=50` (reaches missing label, non-integer, non-positive, bad seed and success).

### component — `tests/test_component.py`
`spec.py` and `tracing.py` each combine several functions with real logic.
1. spec: for `n in range(20)`: `spec = parse_password_spec(random_text(random.Random(n)))` has seed letters in
   `"abcde"`, `2 <= len(seed) <= 6`, `1 <= start <= 80`, `1 <= size <= 10`.
2. tracing near: for seed in `("ab", "abcde", "qwerty")`: `trace_letter`, `trace_fast`, `trace_by_search` give
   `extend(seed, 500)[:500]` letter for letter over positions `0..499`.
3. tracing far: on `"abcde"`, `trace_fast` and `trace_by_search` agree on positions `START_OFFSET .. START_OFFSET + 99`, and
   positions `START_OFFSET + 59 .. START_OFFSET + 66` joined → `"edebcaac"`.
4. extension: `extend("abcde", 61)` has length 71, `[59:67] == "dceacbed"`, ends with `"eacc"`.

### regression — not applicable: attempts.json has no rejected answers (both parts right first try)

### performance — not applicable: part 1 0.00 s, part 2 0.00 s on the real input; no slow-prone part

### contract — `tests/test_contract.py`
Add to `solution/tracing.py` (predicates as named module-level functions next to the decorated function):
- `@deal.pre(position_is_not_negative)` on `trace_with`; `position_is_not_negative(seed: str, position: int,
  find_step: Callable[[int, int], int]) -> bool` = `position >= 0` (without it a negative position silently returns a
  seed letter from the end). If unused parameters trip the gate, use deal's single-argument `_` form as day 07 did.
- `@deal.post(is_not_negative)` on `source_from_step`; `is_not_negative(source: int) -> bool` = `source >= 0` (a wrong
  step makes the source negative).
Cases:
1. With contracts on: `part1(parse(EXAMPLE_TEXT))` → `"dceacbed"`, `part2(parse(EXAMPLE_TEXT))` → `"edebcaac"`,
   `brute2(EXAMPLE_SPEC)` → `"edebcaac"`.
2. Predicates directly: `position_is_not_negative("abcde", 0, step_of)` True, `("abcde", -1, step_of)` False;
   `is_not_negative(0)` True, `is_not_negative(-88)` False.
3. Pre violation: `trace_fast("abcde", -1)` → `deal.PreContractError`.
4. Post violation: `source_from_step(5, 100, 3)` (wrong step: before 8, source `4 - 92 = -88`) → `deal.PostContractError`.

### Coverage map (single-case branches)
- `require_label` missing: unit 4, 7, fuzz 3. `require_positive` < 1: unit 5, functional 8, fuzz 3.
- `require_seed` empty arm: unit 6 only (+ fuzz 3 `""` value); non-letter arm: unit 6, fuzz 3.
- `extend` loop skipped: unit 10, functional 2; seed-too-short raise: unit 12, functional 7.
- `block_step` raise: unit 15 only; `block_step_by_search` raise: unit 16 only.
- `source_from_step` raise: unit 18, 22; `step_of`: unit 14, 19 and every `trace_letter` call.
- `solve.brute1` / `brute2` / `gen` / `offset_positions`: unit 23–25, property 1. `random_text`: unit 8, component 1.
