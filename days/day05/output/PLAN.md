# Day 05 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Puzzle in brief
A "fancy microwave" screen shows a non-negative integer, initially `0`. The input is one line of
whitespace-separated buttons, each in square brackets. Pressing a button transforms the displayed value.
Part 1: collect every DISTINCT value reachable with **at most 3** presses (including 0 presses → `0`),
answer = their sum. Buttons may be pressed any number of times, in any order.

Button kinds (`A`, `B` are non-negative decimal integers written in the token):
| token | name | effect on value `v` |
|---|---|---|
| `[A]` | append | `int(str(v) + str(A))` if `v != 0`, else `A` (screen "0" is replaced) |
| `[*A]` | multiply | `v * A` |
| `[/A]` | divide | `v // A` (floor) |
| `[A->B]` | replace | `int(str(v).replace(str(A), str(B)))` — plain substring replace on the decimal text, then back to int (leading zeros vanish, `"00"` → `0`). `0` with `[0->8]` → `8`. |
| `[oct]` | octal | `int(format(v, "o"))` — the octal digits read as a decimal number (123 → 173, 0 → 0) |
| `[bksp]` | backspace | `v // 10` (one digit → 0; 0 stays 0) |

Note `append` with `v == 0` equals `int("0" + str(A))` == `A`, so the "else" branch is just
`int(str(v) + str(A))` too — use that single formula.

## File structure
- `solution/constants.py`: token text constants: `OCTAL_TOKEN = "oct"`, `BACKSPACE_TOKEN = "bksp"`,
  `MULTIPLY_PREFIX = "*"`, `DIVIDE_PREFIX = "/"`, `REPLACE_ARROW = "->"`, `PART1_PRESSES = 3`, `DECIMAL_BASE = 10`.
- `solution/buttons.py`: the button model + parsing of one token + applying a button.
  - `class ButtonKind(Enum)`: `APPEND, MULTIPLY, DIVIDE, REPLACE, OCTAL, BACKSPACE`.
  - `@dataclass(frozen=True) class Button`: `kind: ButtonKind`, `operand: str` (A as text; `""`-free —
    for OCTAL/BACKSPACE use the token text itself, e.g. `"oct"`), `replacement: str` (B for REPLACE, otherwise
    same as operand). Keep text, because REPLACE works on strings and APPEND concatenates text.
    (If FALSY001 complains about empty strings, this layout already avoids them.)
  - `parse_button(token: str) -> Button`: token WITHOUT brackets. Order of checks: `oct`, `bksp`,
    contains `->` (split once → A, B), starts with `*`, starts with `/`, all digits → APPEND.
    Anything else: `raise ValueError(f"unknown button {token!r}, expected [A], [*A], [/A], [A->B], [oct] or [bksp]")`.
  - `press(value: int, button: Button) -> int`: `match button.kind` dispatch implementing the table above.
- `solution/reach.py`: `reachable(start: int, buttons: tuple[Button, ...], presses: int) -> frozenset[int]`.
- `solution/solve.py`: `type Puzzle = tuple[Button, ...]`; `parse`, `part1` wire the above.
- Tests (written first, per CLAUDE.md): `solution/test_buttons.py`, `solution/test_reach.py`.

## Part 1
- Input size (from peek): one line, 9 buttons (`[0->9] [5] [1->9] [oct] [*7] [bksp] [7] [*9] [/3]`);
  all numbers single digits. Example has 6 buttons.
- Parse format → types: `parse(text) -> tuple[Button, ...]`: `text.split()` each token, strip the
  leading `[` and trailing `]` (validate both present, else `ValueError` naming the token), `parse_button`.
- Target complexity / est. ops: layered BFS over distinct values; ≤ 9 + 9² + 9³ ≈ 820 presses. Trivial.
  Values stay small (≤ ~4 digits for 3 presses).
- Algorithm:
  1. `parse`: tokens → `Button`s as above.
  2. `reachable(0, buttons, PART1_PRESSES)`: `seen = {start}`, `frontier = {start}`; repeat `presses` times:
     `frontier = {press(v, b) for v in frontier for b in buttons} - seen`; `seen |= frontier`.
     Return `frozenset(seen)`. (Dropping already-seen values is safe: a value reached earlier has at least as
     many presses left to spend, and "at most k presses" counts it already.)
  3. `part1(puzzle) = sum(reachable(0, puzzle, PART1_PRESSES))`.
- Verification: example → 4268 (the puzzle lists the 22 values: 0 1 2 4 5 8 9 11 13 36 40 49 81 89 99 119
  121 143 729 819 891 999). Unit tests for `press` from the puzzle text:
  `[3]` on 0 → 3, on 3 → 33; `[*11]` on 0 → 0, on 123 → 1353; `[/7]` on 118 → 16, on 16 → 2;
  `[1->8]` on 101 → 808; `[0->8]` on 0 → 8; `[oct]` on 123 → 173, on 173 → 255; `[bksp]` on 26 → 2, 2 → 0, 0 → 0.
- Edge cases / traps: REPLACE can create leading zeros (`[9->0]` on 90 → "00" → 0) → always `int(...)`;
  REPLACE operand/replacement could be multi-digit → string replace, not per-digit; OCTAL of 0 is 0;
  count each distinct value once (set); 0 presses includes `0` itself (adds 0 to the sum, harmless).
  Division by zero cannot occur in the given input (`[/3]`); don't special-case it.

## Part 2
- Rule change: presses are now UNLIMITED, but the screen holds at most 4 digits. If a button's result
  would exceed 4 digits (i.e. `> 9999`), the press does nothing (value unchanged). Answer = sum of every
  distinct value reachable from `0` with any number of presses (0 included).
- What scaled up (×?): press count 3 → ∞. Naive "enumerate press sequences" is infinite/exponential.
- Naive cost (ops / extrapolated time): sequence enumeration 9^k, unbounded → impossible.
- Escape route: the state is just the displayed value, and it is confined to `0..9999` (10⁴ states).
  Plain graph reachability (BFS to a fixpoint) over values.
- Target complexity / est. ops: O(V · B) = 10⁴ × 9 ≈ 9·10⁴ presses (each a few string ops). < 0.1 s.
- File structure changes:
  - `constants.py`: add `DISPLAY_MAX: Final = 9999` (largest 4-digit value).
  - `buttons.py`: add `press_capped(value: int, button: Button, ceiling: int) -> int`:
    `pressed = press(value, button)`; return `value` if `pressed > ceiling` else `pressed`. (No values can
    go negative, so only the upper bound matters.)
  - `reach.py`: add `reachable_capped(start: int, buttons: tuple[Button, ...], ceiling: int) -> frozenset[int]`.
    Leave `reachable` (part 1, uncapped) untouched.
  - `solve.py`: `part2(puzzle) = sum(reachable_capped(0, puzzle, DISPLAY_MAX))`.
  - Tests first: `test_buttons.py` gets `press_capped` cases; `test_reach.py` gets `reachable_capped` cases.
- Algorithm:
  1. `seen = {start}`, `frontier = {start}`.
  2. While `frontier` is non-empty: `frontier = {press_capped(v, b, ceiling) for v in frontier for b in buttons} - seen`;
     `seen |= frontier`.
  3. Return `frozenset(seen)`. Terminates because all values lie in `0..ceiling` (start 0 ≤ ceiling; capped
     presses never leave the range) and each round adds ≥ 1 new value.
  4. `part2` = sum of that set.
- Edge cases / traps: the cap applies to the RESULT of every button kind (append, multiply, replace with a
  longer B, oct — octal of a 4-digit number can have 5 digits, e.g. oct(4096) = 10000 → no effect).
  The press is a no-op, not a clamp to 9999. Part 1 must stay uncapped (example p1 4268 still includes 999
  etc.; nothing there exceeds 4 digits anyway, but don't change `reachable`).
- Verification: example → 35332647 (and p1 still 4268). Unit tests from the puzzle text:
  `press_capped(4096, [*2], 9999)` → 8192; `press_capped(8192, [*2], 9999)` → 8192;
  `press_capped(9999, [9], 9999)` → 9999 (append would give 99999); `press_capped(4096, [oct], 9999)` → 4096.
  `reachable_capped(0, (Button [/2],), 9999)` → `frozenset({0})`.
  `--diff` vs brute2: no (the fixpoint BFS is the obvious correct algorithm; no cheaper/riskier trick to
  cross-check). `advent-of-code-measure-scaling`: not applicable (no size/steps parameter; the state space is fixed at 10⁴).

## Test plan
All files live in `days/day05/tests/`. Imports: `from days.day05.solution import solve`,
`from days.day05.solution.buttons import Button, ButtonKind, classify, classify_symbolic, is_symbolic, operands,
parse_button, press, press_capped`, `from days.day05.solution.reach import reachable, reachable_capped`,
`from days.day05.solution.constants import DISPLAY_MAX, PART1_PRESSES`. The existing `solution/test_buttons.py` /
`solution/test_reach.py` stay as they are. Shorthand below: `b("x")` means `parse_button("x")` (a local test
helper, or call `parse_button` inline).

### smoke — `tests/test_smoke.py`
1. `test_examples_run_fast`: `seconds = day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})`
   (day 5) → every value `< 1.0` (example1 runs p1 and p2).

### unit — `tests/test_unit.py`
`is_symbolic` / `classify_symbolic`:
1. `is_symbolic` parametrized: `"oct"` → True, `"bksp"` → True, `"1->9"` → True, `"*7"` → False, `"5"` → False.
2. `classify_symbolic`: `"oct"` → `OCTAL`, `"bksp"` → `BACKSPACE`, `"12->3"` → `REPLACE`.
`classify` (one case per return line):
3. `"*11"` → `MULTIPLY`, `"/7"` → `DIVIDE`, `"42"` → `APPEND`, `"oct"` → `OCTAL`, `"0->8"` → `REPLACE`.
4. `classify("abc")`, `classify("")`, `classify("-3")`, `classify("octa")` each raise `ValueError` whose message
   contains `repr(token)` and `"expected"` — the only cases covering the `raise` in `classify`.
`operands`:
5. `operands(ButtonKind.REPLACE, "12->345")` → `("12", "345")`; `operands(ButtonKind.REPLACE, "1->2->3")` →
   `("1", "2->3")` (split once).
6. `operands(ButtonKind.MULTIPLY, "*11")` → `("11", "*11")`; `operands(ButtonKind.DIVIDE, "/7")` → `("7", "/7")`.
7. `operands(ButtonKind.APPEND, "3")` → `("3", "3")`; `operands(ButtonKind.OCTAL, "oct")` → `("oct", "oct")`.
`parse_button`:
8. `"3"` → `Button(APPEND, "3", "3")`; `"*11"` → `Button(MULTIPLY, "11", "*11")`; `"/7"` → `Button(DIVIDE, "7", "/7")`;
   `"1->8"` → `Button(REPLACE, "1", "8")`; `"oct"` → `Button(OCTAL, "oct", "oct")`; `"bksp"` → `Button(BACKSPACE, "bksp", "bksp")`.
`press` (puzzle-text values, one per `case` arm), parametrized `(screen, token, expected)`:
9. APPEND: `(0, "3", 3)`, `(3, "3", 33)`, `(12, "45", 1245)`.
10. MULTIPLY: `(0, "*11", 0)`, `(123, "*11", 1353)`.
11. DIVIDE: `(118, "/7", 16)`, `(16, "/7", 2)`, `(1, "/3", 0)`.
12. REPLACE: `(101, "1->8", 808)`, `(0, "0->8", 8)`, `(90, "9->0", 0)` (leading zeros vanish),
    `(1212, "12->345", 345345)` (multi-digit), `(7, "1->9", 7)` (no occurrence).
13. OCTAL: `(123, "oct", 173)`, `(173, "oct", 255)`, `(0, "oct", 0)`, `(8, "oct", 10)`.
14. BACKSPACE: `(26, "bksp", 2)`, `(2, "bksp", 0)`, `(0, "bksp", 0)`.
`press_capped`:
15. `press_capped(4096, b("*2"), 9999)` → 8192; `press_capped(8192, b("*2"), 9999)` → 8192 (no-op branch);
    `press_capped(9999, b("9"), 9999)` → 9999; `press_capped(4096, b("oct"), 9999)` → 4096.
16. `press_capped(999, b("9"), 9999)` → 9999 (result == ceiling is kept: boundary of `pressed > ceiling`).
`reachable`:
17. `reachable(0, (), 3)` → `frozenset({0})`; `reachable(0, (b("5"),), 0)` → `frozenset({0})` (loop body never runs).
18. `reachable(0, (b("5"),), 3)` → `frozenset({0, 5, 55, 555})`.
19. `reachable(7, (b("bksp"),), 3)` → `frozenset({7, 0})` (frontier empties early, later rounds stay empty).
`reachable_capped`:
20. `reachable_capped(0, (b("/2"),), 9999)` → `frozenset({0})`.
21. `reachable_capped(0, (b("9"),), 9999)` → `frozenset({0, 9, 99, 999, 9999})`.
22. `reachable_capped(0, (b("9"),), 99)` → `frozenset({0, 9, 99})`; `reachable_capped(5, (b("*2"),), 20)` →
    `frozenset({5, 10, 20})`.
23. `reachable(0, solve.parse("[9] [*9] [/2] [1->9] [oct] [bksp]"), PART1_PRESSES)` equals the puzzle's 22 values
    `{0, 1, 2, 4, 5, 8, 9, 11, 13, 36, 40, 49, 81, 89, 99, 119, 121, 143, 729, 819, 891, 999}` (literal text, no file).

### functional — `tests/test_functional.py` (hand-computed, literal text)
1. `solve.part1(solve.parse("[5]"))` → 615 (0+5+55+555); `solve.part2(solve.parse("[5]"))` → 6170 (adds 5555;
   55555 is a no-op).
2. `solve.part1(solve.parse("[1] [*2]"))` → 172 (sets {0}, {1}, {11, 2}, {111, 22, 21, 4}).
3. `solve.part1(solve.parse("[7] [oct]\n"))` → 976 (0, 7, 77, 777, oct(77)=115).
4. `solve.part1(solve.parse("[0->8]"))` → 8; `solve.part2(solve.parse("[0->8]"))` → 8.
5. `solve.part2(solve.parse("[9]"))` → 11106 (0+9+99+999+9999).
6. `solve.part1(solve.parse("[bksp]"))` → 0 and `solve.part2(...)` → 0; `solve.parse("")` → `()`,
   `part1(())` → 0, `part2(())` → 0.
7. `solve.parse("  [5]\t[*3]\n\n")` → `(Button(APPEND, "5", "5"), Button(MULTIPLY, "3", "*3"))` (any whitespace).
8. `solve.parse("5")`, `solve.parse("[5")`, `solve.parse("5]")` raise `ValueError` mentioning `"[ ]"` — the only
   cases covering the `raise` in `strip_brackets`; `solve.parse("[x]")` raises `ValueError` from `classify`.

### acceptance — nothing to plan
`output/answers.json` already holds `example1.txt` p1 = 4268 and p2 = 35332647; `tests/test_days.py` checks them.

### property — `tests/test_property.py`
Strategy `tokens = st.one_of(st.integers(0, 99).map(str), st.integers(0, 9).map(lambda n: f"*{n}"),
st.integers(1, 9).map(lambda n: f"/{n}"), st.tuples(st.integers(0, 9), st.integers(0, 9)).map(lambda p: f"{p[0]}->{p[1]}"),
st.just("oct"), st.just("bksp"))`; `button_sets = st.lists(tokens, min_size=1, max_size=4).map(lambda ts: tuple(map(parse_button, ts)))`.
`max_examples=50` each.
1. Parse round trip: for `st.lists(tokens, max_size=6)`, `solve.parse(" ".join(f"[{t}]" for t in ts))` ==
   `tuple(parse_button(t) for t in ts)`.
2. Brute-force agreement: for `button_sets` and `k in st.integers(0, 3)`, `reachable(0, buttons, k)` equals the set
   of `functools.reduce(press, seq, 0)` over every `seq in itertools.product(buttons, repeat=j)` for `0 <= j <= k`.
3. Monotone in presses: `reachable(0, buttons, k) <= reachable(0, buttons, k + 1)` for `k in 0..2`.
4. Capped closure: for `button_sets`, `ceiling in st.integers(0, 999)`, `s = reachable_capped(0, buttons, ceiling)`:
   `0 in s`, `max(s) <= ceiling`, and `press_capped(v, btn, ceiling) in s` for every `v in s`, `btn in buttons`.
5. `press_capped` range: for `screen in st.integers(0, 9999)`, `token in tokens`, `ceiling in st.integers(0, 9999)`,
   result `r` satisfies `r == screen or r <= ceiling`, and `r == press(screen, btn)` whenever `press(...) <= ceiling`.
6. Order independence: `part1(buttons) == part1(tuple(reversed(buttons)))` and the same for `part2` (ceiling path),
   for `button_sets`.

### fuzz — `tests/test_fuzz.py`
1. `st.text(max_size=40)` → `solve.parse(text)` either returns a `tuple` whose elements are all `Button`, or raises
   `ValueError` (documented for missing brackets / unknown token); nothing else. `max_examples=50`.
2. `st.text(alphabet="[]0123456789*/->octbksp \n", max_size=40)` → same contract as 1 (biases towards near-valid
   tokens such as `[*]`, `[->]`, `[1->]`, which parse fine). `max_examples=50`.

### component — `tests/test_component.py`
`buttons.py` as a whole (parse_button + press + press_capped together), since `buttons.py` and `reach.py` both hold
real logic:
1. Pressing the example's six buttons in token order from 0, `functools.reduce(press, map(parse_button,
   ["9", "*9", "/2", "1->9", "oct", "bksp"]), 0)`: 9 → 81 → 40 → 40 → 50 → 5, result 5.
2. Same sequence through `press_capped(…, 9999)` gives the same 5 (nothing exceeds the cap).
3. `reach.py` as a whole: `reachable(0, buttons, 3) <= reachable_capped(0, buttons, DISPLAY_MAX)` for the example's
   buttons (every ≤3-press value is ≤ 999, so no press there was capped).

### regression — not applicable: attempts.json has no rejected answers (both parts right first try)
### performance — not applicable: both parts measured 0.00 s / 0.02 s; part 2's state space is fixed at 10⁴ values
### contract — `tests/test_contract.py`
- `reachable_capped` in `reach.py` gets `@deal.pre(start_within_ceiling)` and `@deal.ensure(bounded_by_ceiling)`, with
  the named predicates in `reach.py`, following `lib/search.py`'s `starts_at_zero` signature style:
  - `def start_within_ceiling(start: int, buttons: tuple[Button, ...], ceiling: int) -> bool: return 0 <= start <= ceiling`
  - `def bounded_by_ceiling(start: int, buttons: tuple[Button, ...], ceiling: int, result: frozenset[int]) -> bool:
    return start in result and max(result) <= ceiling` (deal passes the call's arguments plus `result=`; all
    callers pass the three arguments positionally).
  (`press` is NOT decorated: it runs ~10⁵ times in part 2 and deal's per-call overhead would cost seconds.)
- Cases:
  1. `solve.part2(solve.parse(example text))` == 35332647 runs without contract error; unit 20–22 also pass under it.
  2. `start_within_ceiling(0, (), 9999)` True; `start_within_ceiling(10, (), 5)` False.
  3. Pre-violation: `reachable_capped(10, (), 5)` raises `deal.PreContractError`.
  4. Post-violation: the test defines `def overshoot(start: int, buttons: tuple[Button, ...], ceiling: int) ->
     frozenset[int]: return frozenset({start, ceiling + 1})`, wraps it as `deal.ensure(bounded_by_ceiling)(overshoot)`;
     calling it with `(0, (), 5)` raises `deal.PostContractError`.

### Coverage map
- `buttons.classify`: each `return` by unit 3; the `raise` only by unit 4 (functional 8 reaches it via `parse`).
- `buttons.operands`: REPLACE unit 5, MULTIPLY/DIVIDE unit 6, fall-through unit 7.
- `buttons.press`: every `case` arm by units 9–14 (OCTAL also by functional 3).
- `buttons.press_capped`: no-op branch only by unit 15 (`8192`, `9999`, `4096` cases) and functional 1/5; kept branch unit 15/16.
- `reach.reachable` / `reachable_capped`: units 17–23, functional 1–6; contract predicates by contract 1–4.
- `solve.strip_brackets` `raise`: functional 8 only; `parse`/`part1`/`part2`: functional 1–7, smoke.

## After review (published by hand)

The review rejected the `Button(kind, operand, replacement)` model above: `replacement` held the whole token for
five of six kinds, and `press` re-parsed the operand on every press. The published code models one frozen record
per kind instead (`Append(digits)`, `Multiply(factor)`, `Divide(divisor)`, `Replace(old_digits, new_digits)`,
`Octal()`, `Backspace()`; `type Button` is their union), parsed once in `solution/buttons/parsing.py` and matched in
`solution/buttons/pressing.py`. `classify`, `classify_symbolic`, `is_symbolic` and `operands` are gone, and the unit
tests check `parse_button` against the records. Modules live in `solution/buttons/` and `tests/unit/` to stay within
the 8-modules-per-package limit.
