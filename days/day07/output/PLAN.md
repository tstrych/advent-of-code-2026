# Day 07 plan  (written by the planner/Opus, implemented by Sonnet; precise enough to need no puzzle text)

## Puzzle in one paragraph
Each input line is one instruction about a named 2D location (name = capital letters, e.g. `A`, `GTFRMP`,
`SHOVEL`). Three line shapes:
- `X is at 123,456` → X's position is (123, 456).
- `Y is -2,+8 from X` → Y = X + (-2, +8). Signs are always written (`+0`, `-0` occur).
- `Z is between X and Y` → Z = exact midpoint of X and Y ((X + Y) / 2 per axis).
Part 1: print SHOVEL's position as the string `"x,y"` (e.g. `"10185,13797"`). Many instructions are noise.

## Input facts (explore.py on the real input; the example shows only some of these)
- 791 lines: 114 `at`, 331 `from`, 346 `between`. Coordinates −478..17226.
- **Names repeat**: 588 distinct names, 187 named by 2 instructions, 8 by 3. Contrary to the puzzle text, a
  location can have several instructions; some of them are unusable.
- **309 names are referenced but never defined** (dangling, like `H` in the example's `G is +0,-0 from H`).
  So "take the last/first instruction per name and recurse" can hit an unknown name → wrong design.
- A full fixed point over all instructions locates 233 locations, **0 conflicts** (all usable instructions
  for a name agree), every midpoint is an integer. SHOVEL is located.
- Possible cycles are harmless for the fixed point below.

## Vocabulary
- `location`: a name (`type Location = str`); not: node, place, point.
- `position`: integer coordinates of a location (`Position(x, y)` NamedTuple, `format_position`); not: coords, point.
- `instruction`: one input line, union of the three kinds below (`type Instruction = Fixed | Offset | Midpoint`).
- `line`: the text of one instruction (`instruction_lines` = the generated ones).
- `pair`: the `x,y` text of a position or step.
- `pass`: one sweep over all instructions.
- `reference`: an independent brute method used to check a part (`locate_target`, `locate_by_least_squares`).
- `translation`: a displacement applied to every fixed position (a property test of both answers).
- `fixed`: kind "X is at x,y" (`Fixed(location, position)`).
- `offset`: kind "Y is dx,dy from X" (`Offset(location, anchor, step)`); `anchor` = the location it is measured from,
  `step` = the (dx, dy) as a `Position`; not: delta, shift, move.
- `midpoint`: kind "Z is between X and Y" (`Midpoint(location, first, second)`); `first`/`second` = the two ends;
  not: between-ness, halfway, centre.
- `known`: the mapping location → position found so far (`type Known = dict[Location, Position]` inside
  functions, returned as `Mapping[Location, Position]`).
- `target`: the location whose position is asked, `TARGET = "SHOVEL"` in `solution/constants.py`.
- `locate`: compute positions (`locate_all`, `locate_target` in brute).
- `dependency`: a location an instruction needs known first (an anchor, or the two ends).
- `ready`: an instruction whose every dependency is known.
- `noise`: generated instructions that can never be used (they point to undefined locations).
- `barrel`: the part 2 target, the location literally named `X` (`BARREL_TARGET = "X"` in `constants.py`).
- `equation`: one instruction read as a linear relation between positions (`Equation(coefficients, right_side)`):
  sum of `coefficients[location] * position(location)` = `right_side`, the same coefficients on both axes.
  `coefficients`: `dict[Location, Fraction]` with no zero entries; `right_side`: `Scaled` = `tuple[Fraction, Fraction]` (x, y).
  not: row, constraint, relation.
- `right_side`: the number an equation sums to; "constant(s)" only ever means the puzzle constants in `constants.py`.
- `pivot`: a location an equation was normalised on during elimination (its coefficient 1, absent from every other
  pivot's equation); `pivots`: `dict[Location, Equation]`.
- `reduce`: subtract multiples of pivot equations so an equation holds no pivot location.
- `determined`: a location whose pivot equation has only itself as coefficient (its position is fixed by all
  instructions together); not: solved, resolved.
- `gadget`: the generated instructions that fix the barrel only together ("A is d from X", "X is between A and C").

## File structure
- `instructions.py`, `locating.py` and `reference.py` live in the subpackage `solution/locations/` (8-module limit);
  their tests stay directly in `solution/`.
- `solution/constants.py`: `TARGET = "SHOVEL"`, `AT_WORD = "at"`, `BETWEEN_WORD = "between"`, `MIDPOINT_DIVISOR = 2`,
  `AND_WORD`, `FROM_WORD` and the generator's `GENERATED_*` sizes.
- `solution/instructions.py`: types + parsing.
  - `class Position(NamedTuple): x: int; y: int`
  - `@dataclass(frozen=True) class Fixed: location: str; position: Position`
  - `@dataclass(frozen=True) class Offset: location: str; anchor: str; step: Position`
  - `@dataclass(frozen=True) class Midpoint: location: str; first: str; second: str`
  - `type Location = str`, `type Instruction = Fixed | Offset | Midpoint`
  - `parse_instruction(line: str) -> Instruction`, `parse_instructions(text: str) -> tuple[Instruction, ...]`
  - `format_position(position: Position) -> str` → `f"{x},{y}"`.
  - `dependencies_of(instruction: Instruction) -> tuple[Location, ...]`: `Fixed` → none, `Offset` → its anchor,
    `Midpoint` → both ends; shared by `locating.py` and `reference.py`.
- `solution/locating.py`: the fixed point.
  - `is_ready(instruction: Instruction, known: Mapping[Location, Position]) -> bool` = every location of
    `dependencies_of(instruction)` is known.
  - `position_of(instruction: Instruction, known: Mapping[Location, Position]) -> Position` (precondition: ready;
    no `None`-returning variant, the gate forbids `X | None`).
  - `locate_all(instructions: Sequence[Instruction]) -> Mapping[Location, Position]`.
- `solution/reference.py`: `locate_target(instructions, target) -> Position` (brute, different algorithm) and
  `generate_text(rng: random.Random) -> str` for `gen`.
- `solution/solve.py`: `type Puzzle = tuple[Instruction, ...]`; `parse` = `parse_instructions`; `part1`, `brute1`, `gen`.
- Tests: `solution/test_instructions.py`, `solution/test_locating.py`, `solution/test_reference.py` (written before
  each module).

## Part 1
- Input size: 791 instructions, ~600 names.
- Parse format → types: split line on spaces, `words = line.split()`; `words[0]` = location; `words[2]` decides kind:
  - `words[2] == AT_WORD` → `Fixed(words[0], Position(*ints(words[3])))`.
  - `words[2] == BETWEEN_WORD` → `Midpoint(words[0], words[3], words[5])`.
  - otherwise (`words[3] == "from"`) → `Offset(words[0], words[4], Position(*ints(words[2])))`.
  Use `from lib.parsing import ints, lines` (`ints` reads `-161` as −161 and `+17` as 17, `-0` as 0).
  Anything else (wrong word count, `ints` not giving 2 numbers) → `ValueError` quoting the line.
- Target complexity: worklist fixed point O(rounds × n), rounds ≤ ~15 → ~10⁴ ops. Instant.
- Algorithm:
  1. `parse_instructions(text)`: `parse_instruction` per non-empty line from `lines(text)`.
  2. `locate_all(instructions)`: `known: dict = {}`; repeat passes over all instructions: for each instruction
     whose `location` is not yet in `known` and `is_ready(instruction, known)`, set
     `known[location] = position_of(instruction, known)`; stop when a pass adds nothing. Return `known`.
     (Simple repeated passes are fine; ≤ ~15 passes × 791.)
  3. `is_ready`: `all(location in known for location in dependencies_of(instruction))`.
  4. `position_of`: `Fixed` → its position; `Offset` → `known[anchor] + step` per axis; `Midpoint` →
     `sum_x = first.x + second.x`; if `sum_x % MIDPOINT_DIVISOR` or the y sum is odd raise
     `ValueError(f"midpoint of {location} is not integral: {sum_x},{sum_y}")`; else `sum // 2`.
  5. `part1(puzzle)`: `known = locate_all(puzzle)`; if `TARGET not in known` raise
     `LookupError(f"{TARGET} cannot be located from {len(puzzle)} instructions")`; return
     `format_position(known[TARGET])`.
- Edge cases / traps: duplicate names (first usable instruction wins; inputs are consistent), dangling names
  (never ready, ignored), noise `+0,-0`, instructions listed before their dependencies (order-independent loop).
  Do NOT use a dict name → instruction (loses duplicates).
- Example: `example1.txt` → `"10185,13797"` (G/H are never located).

## Brute / diff
- `brute1(puzzle)`: `format_position(locate_target(puzzle, TARGET))`. `locate_target` = depth-first recursion:
  group instructions by location (`dict[Location, list[Instruction]]`), `locate(location, visiting: frozenset)`
  tries each instruction of that location in order, recursing into its dependencies (skip if the dependency is in
  `visiting` or undefined); first instruction whose dependencies are all located gives the position. Raise
  `LookupError` if none. (Exponential worst case, fine for gen sizes.)
- `gen(rng) -> str` via `generate_text(rng)`: build true positions top-down: `build(location, depth)` picks a kind
  (depth 0 → fixed): fixed → emit `"{L} is at {x},{y}"`; offset → new anchor name, step in −9..9, anchor
  position = position − step, emit `"{L} is {dx:+d},{dy:+d} from {A}"`, build anchor; midpoint → new name `P`
  with a random position, `Q` with `2*position − P`, emit `"{L} is between {P} and {Q}"`, build both. Start with
  `build("SHOVEL", rng.randint(0, 4))`, positions random in 0..50. Then add 0–4 noise lines (unique fresh names
  referencing undefined fresh names, and extra instructions for already-built names pointing to undefined names),
  shuffle, join with `"\n"`. Fresh names: letters from a counter (`A`, `B`, … `AA`), never `SHOVEL`.

## Part 2
Question: "What are the coordinates of the `X`?" Reading taken (most literal): the location **named `X`**. The real
input has exactly one line naming it: `X is between TW and VJVF`. Answer format as part 1: `"x,y"`.
- What scaled up: nothing in size; the barrel cannot be located by part 1's forward fixed point, **nor** by
  two-way propagation (offsets used both ways, a midpoint giving any one of its three locations from the other two):
  explore.py measured 289 located, barrel not among them. Its position is fixed only by several instructions at once
  (e.g. a location is an offset *from* X and X is the midpoint of it and a known one).
- Escape route: read every instruction as a linear equation and solve them all at once (exact `Fraction`
  Gauss–Jordan). explore.py on the real input: the whole system determines 607 locations on each axis, 0
  inconsistent equations, SHOVEL = `10599,11485` (agrees with part 1), barrel integral.
- Naive / target: ~791 equations, ~900 unknowns (588 defined + 309 dangling), equations have ≤ 3 coefficients but fill in;
  incremental reduction ≈ 791 × (pivots touched × equation size) ≲ 1e6–1e7 Fraction ops → about a second.
  Both axes share the coefficients, so ONE elimination carries the (x, y) right side.
- File structure changes:
  - `constants.py`: add `BARREL_TARGET = "X"`.
  - new `solution/locations/system.py` (+ test `solution/test_system.py`, written first):
    - `type Scaled = tuple[Fraction, Fraction]`
    - `class Equation(NamedTuple): coefficients: dict[Location, Fraction]; right_side: Scaled` (treat as immutable:
      build new dicts, never mutate one that's stored).
    - `equation_of(instruction: Instruction) -> Equation`
    - `reduce_equation(equation: Equation, pivots: Mapping[Location, Equation]) -> Equation`
    - `eliminate(equations: Iterable[Equation]) -> dict[Location, Equation]` (the pivots)
    - `determined_position(instructions: Sequence[Instruction], target: Location) -> Position`
    - small private helpers `_minus_multiple(equation, factor, pivot_equation) -> Equation`, `_normalised(equation, pivot) -> Equation`,
      `_with_pivot(pivots, reduced) -> dict[Location, Equation]` (a new dict, the argument is not mutated).
  - new `solution/locations/dense.py` (+ `solution/test_dense.py`): `locate_by_least_squares(instructions, target) -> Position`
    (brute2, numpy).
  - `reference.py`: `generate_text` also writes the barrel gadget (below).
  - `solve.py`: `part2`, `brute2`.
- Algorithm:
  1. `equation_of`: accumulate into a fresh dict, then drop zero coefficients (a name may repeat in one instruction):
     - `Fixed(L, p)` → `{L: 1}` = `(p.x, p.y)`.
     - `Offset(L, A, s)` → `{L: 1, A: −1}` = `(s.x, s.y)`.
     - `Midpoint(Z, P, Q)` → `{Z: 2, P: −1, Q: −1}` = `(0, 0)`.
     All values `Fraction`.
  2. `reduce_equation`: for each location in a snapshot of the equation's coefficients that is in `pivots`, with
     `factor` = its current coefficient (skip if now 0): equation = equation − factor × pivots[location] (coefficients and
     both right-side axes; drop zeros). Pivot equations are kept fully reduced, so one pass suffices.
  3. `eliminate`: `pivots = {}`; for each equation: `reduced = reduce_equation(equation, pivots)`. If no coefficients:
     right side must be `(0, 0)`, else raise `ValueError(f"instructions contradict each other: 0 = {right_side}")`; continue.
     Else `pivots = _with_pivot(pivots, reduced)`: `pivot = min(reduced.coefficients)` (deterministic),
     `normalised` = reduced divided by its pivot coefficient; in a new dict, every existing pivot equation holding
     `pivot` is replaced by itself − coefficient × `normalised`, and `pivot: normalised` is added. Return pivots.
  4. `determined_position(instructions, target)`: `pivots = eliminate(map(equation_of, instructions))`;
     (no `None`-returning lookups: test `target in pivots`). If target not a pivot or its coefficients
     ≠ `{target: 1}`, raise `LookupError(f"{target} is not determined by {len(instructions)} instructions")`.
     If either right-side axis has denominator ≠ 1, raise `ValueError` with the value. Return `Position(int(x), int(y))`.
     Note: a determined target is always a pivot: a non-pivot is undetermined.
  5. `part2(puzzle)`: `format_position(determined_position(puzzle, BARREL_TARGET))`.
- Edge cases: dangling names (undetermined, harmless); repeated / redundant instructions (reduce to 0 = 0);
  `G is +0,-0 from H` (fine); same name twice in one instruction (e.g. `Y is +1,+1 from Y` gives empty coefficients
  with right side ≠ 0 → contradiction error; real input has none: 0 inconsistent).
- Example: `example2.txt` (hand-made, the puzzle gives no part 2 example): C=(10,20), A = X+(4,−8), X = mid(A, C)
  → X = (14,12) → `"14,12"`; `Q is +1,+1 from R` is noise. example1 has no X (no p2 entry).
- Unit tests for `system.py`: `equation_of` per kind (incl. repeated name); `eliminate` on example2's equations
  determines X, A, C, not Q/R; contradiction `ValueError`; `determined_position` on example1 text gives SHOVEL
  `10185,13797` (same as part 1) and raises `LookupError` for `G`.

## Brute / diff (part 2)
- `brute2(puzzle)`: `format_position(locate_by_least_squares(puzzle, BARREL_TARGET))`, a different method:
  1. Index all locations named in instructions (sorted) → column numbers; build dense float matrix `A`
     (`numpy.zeros((len(instructions), n))`) and `b` (`len × 2`) from the same coefficients as step 1 (write the
     coefficient filling directly, don't reuse `equation_of`, so the diff is independent).
  2. `solution = numpy.linalg.lstsq(A, b, rcond=None)[0]`.
  3. Determined test: `matrix_rank(vstack([A, unit_row(target)])) == matrix_rank(A)`, else `LookupError`.
     Consistency: `allclose(A @ solution, b)` else `ValueError`.
  4. Return `Position(round(solution[t, 0]), round(solution[t, 1]))` (min-norm least squares is exact for a
     determined location of a consistent system).
- `gen(rng)` stays one function for both parts: after building SHOVEL, `generate_text` adds the **gadget**: barrel
  position `P` random, `step` = `_random_step`, ends `first` = `A` and `second` = `C`, both fresh; `C` has position
  `P − step` and is built via `build(C, …, rng.randint(0, GENERATED_DEPTH))`; write `"{A} is {step} from X"` and `"X is between {A} and {C}"`
  (A = P + step, so mid(A, C) = P). Then noise, shuffle. Fresh names must never be `X` or `SHOVEL`: skip both in
  `_fresh_locations`. Forward propagation never locates X here, so the diff exercises the system.
- Verification: `uv run advent-of-code-check 7 --examples` (example2 p2 = `14,12`), then `uv run advent-of-code-check 7 --diff`,
  then `uv run advent-of-code-check 7`; expected real answer per explore.py: `14464,16258`. No size parameter → no
  measure-scaling command.

## Test plan
Shared literals (put them in each test module that needs them, or in `tests/instructions_text.py`; no puzzle
files except in smoke):
- `EXAMPLE1` = the 8 lines of `example1.txt` as a literal string:
  `"A is at 10606,13707\nB is +17,-161 from A\nC is -91,+60 from D\nE is at 10379,13888\nG is +0,-0 from H\nSHOVEL is between F and C\nF is at 9960,13817\nD is between E and B\n"`.
- `EXAMPLE1_KNOWN` = `{"A": Position(10606, 13707), "B": Position(10623, 13546), "C": Position(10410, 13777),
  "D": Position(10501, 13717), "E": Position(10379, 13888), "F": Position(9960, 13817), "SHOVEL": Position(10185, 13797)}`
  (no `G`, no `H`).
- `GADGET` = `example2.txt` as a literal: `"C is at 10,20\nA is +4,-8 from X\nX is between A and C\nQ is +1,+1 from R\n"`
  (barrel X = (14,12), A = (18,4), C = (10,20); Q/R undetermined).
- `THIRDS` = `"A is between X and C\nX is between A and D\nC is at 0,0\nD is at 3,6\n"` (X = 2D/3 = (2,4), A = (1,2);
  elimination passes through non-integer fractions).
- `F = Fraction` in expectations below.

### smoke — `tests/test_smoke.py`
1. `day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})` runs every example with an
   expected answer (example1.p1, example2.p2) end to end; assert the returned seconds `< 1.0`.

### unit — `tests/unit/` (split by module, 200-line limit)
Files: instructions → `tests/unit/test_parsing.py` (1–11), locating → `tests/unit/test_passes.py` (12–23),
system → `tests/unit/test_equations.py` (24–38), dense + reference + solve → `tests/unit/test_references.py` (39–49).
instructions:
1. `parse_instruction("A is at 10606,13707")` → `Fixed("A", Position(10606, 13707))`.
2. `parse_instruction("B is +17,-161 from A")` → `Offset("B", "A", Position(17, -161))`.
3. `parse_instruction("G is +0,-0 from H")` → `Offset("G", "H", Position(0, 0))`.
4. `parse_instruction("SHOVEL is between F and C")` → `Midpoint("SHOVEL", "F", "C")`.
5. `parse_instruction("A is at 1,2,3")` → `ValueError` matching `"expected two numbers in instruction: A is at 1,2,3"`.
6. `parse_instruction("B is up from A")` → `ValueError` matching `"expected two numbers"` (zero numbers, offset arm).
7. `parse_instruction("A is near B")` → `ValueError` matching `"expected an at, from or between instruction: A is near B"`.
8. `parse_instruction("Z is between X or Y")` → `ValueError` matching `"expected an at, from or between"` (wrong `and` word).
9. `parse_instructions("C is at 10,20\n\nA is +4,-8 from X\n")` → `(Fixed("C", Position(10, 20)), Offset("A", "X", Position(4, -8)))`
   (blank line skipped).
10. `parse_instructions("A is at 1,1\nA is at 1,1")` has length 2 (repeated locations kept).
11. `format_position(Position(10185, 13797))` → `"10185,13797"`; `format_position(Position(-478, 0))` → `"-478,0"`.
locating:
12. `is_ready(Fixed("A", Position(0, 0)), {})` → `True`.
13. `is_ready(Offset("B", "A", Position(1, 1)), {})` → `False`; with `{"A": Position(0, 0)}` → `True`.
14. `is_ready(Midpoint("Z", "P", "Q"), {"P": Position(0, 0)})` → `False`; with P and Q known → `True`.
15. `position_of(Fixed("A", Position(3, 4)), {})` → `Position(3, 4)`.
16. `position_of(Offset("B", "A", Position(17, -161)), {"A": Position(10606, 13707)})` → `Position(10623, 13546)`.
17. `position_of(Midpoint("D", "E", "B"), {"E": Position(10379, 13888), "B": Position(10623, 13546)})` → `Position(10501, 13717)`.
18. `position_of(Midpoint("Z", "P", "Q"), {"P": Position(-3, 0), "Q": Position(1, -4)})` → `Position(-1, -2)`.
19. `position_of(Midpoint("Z", "P", "Q"), {"P": Position(0, 0), "Q": Position(1, 0)})` → `ValueError` matching
    `"midpoint of Z is not integral: 1,0"`; with Q = `Position(2, 1)` → matching `"is not integral: 2,1"`
    (only case for the y-odd half of the `or`).
20. `locate_all(parse_instructions(EXAMPLE1))` → `EXAMPLE1_KNOWN` exactly (G/H dangling, never ready).
21. `locate_all(parse_instructions("B is +1,+0 from A\nA is at 0,0"))` → `{"A": Position(0, 0), "B": Position(1, 0)}`
    (dependency listed after: needs a second pass).
22. `locate_all(parse_instructions("A is +5,+5 from U\nA is at 1,1\nA is at 9,9"))` → `{"A": Position(1, 1)}`
    (first usable instruction wins).
23. `locate_all(())` → `{}`.
system:
24. `equation_of(Fixed("A", Position(3, -4)))` → `Equation({"A": F(1)}, (F(3), F(-4)))`.
25. `equation_of(Offset("B", "A", Position(17, -161)))` → `Equation({"B": F(1), "A": F(-1)}, (F(17), F(-161)))`.
26. `equation_of(Midpoint("Z", "P", "Q"))` → `Equation({"Z": F(2), "P": F(-1), "Q": F(-1)}, (F(0), F(0)))`.
27. Repeated names: `equation_of(Midpoint("Z", "P", "P"))` → `Equation({"Z": F(2), "P": F(-2)}, (F(0), F(0)))`;
    `equation_of(Midpoint("Z", "Z", "Q"))` → `Equation({"Z": F(1), "Q": F(-1)}, (F(0), F(0)))`;
    `equation_of(Offset("Y", "Y", Position(1, 1)))` → `Equation({}, (F(1), F(1)))` (zero coefficient dropped).
28. `reduce_equation(Equation({"B": F(1), "A": F(-1)}, (F(17), F(-161))), {"A": Equation({"A": F(1)}, (F(10606), F(13707)))})`
    → `Equation({"B": F(1)}, (F(10623), F(13546)))`.
29. `reduce_equation(equation, {})` → `equation` unchanged (use case 25's equation).
30. `reduce_equation(Equation({"A": F(1), "B": F(1)}, (F(3), F(3))), {"A": Equation({"A": F(1), "B": F(1)}, (F(1), F(1))),
    "B": Equation({"B": F(1)}, (F(5), F(5)))})` → `Equation({}, (F(2), F(2)))` (B cancelled by A's pivot before its
    turn: only case for `location in reduced.coefficients` being false).
31. `eliminate(map(equation_of, parse_instructions(GADGET)))` → keys `{"A", "C", "Q", "X"}`;
    `X` → `Equation({"X": F(1)}, (F(14), F(12)))`, `A` → `Equation({"A": F(1)}, (F(18), F(4)))`,
    `C` → `Equation({"C": F(1)}, (F(10), F(20)))`, `Q` → `Equation({"Q": F(1), "R": F(-1)}, (F(1), F(1)))`
    (X's pivot reduces A's pivot: the non-trivial `_reduced_by` branch; C's pivot hits its early return).
32. `eliminate(map(equation_of, parse_instructions("A is at 1,2\nA is at 1,2")))` → `{"A": Equation({"A": F(1)}, (F(1), F(2)))}`
    (redundant equation reduces to 0 = 0 silently).
33. `eliminate(map(equation_of, parse_instructions("A is at 1,2\nA is at 1,3")))` → `ValueError` matching
    `"instructions contradict each other: 0 = 0,1"`.
34. `eliminate([equation_of(Offset("Y", "Y", Position(1, 1)))])` → `ValueError` matching `"0 = 1,1"`.
35. `determined_position(parse_instructions(EXAMPLE1), "SHOVEL")` → `Position(10185, 13797)`.
36. `determined_position(parse_instructions(EXAMPLE1), "G")` → `LookupError` matching `"G is not determined by 8 instructions"`
    (G is a pivot with H in its equation: second half of the `or`).
37. `determined_position(parse_instructions(GADGET), "R")` → `LookupError` matching `"R is not determined by 4 instructions"`
    (R is no pivot: first half of the `or`).
38. `determined_position(parse_instructions("A is at 0,0\nB is at 1,1\nZ is between A and B"), "Z")` → `ValueError`
    matching `"position of Z is not integral: 1/2,1/2"`; with `B is at 2,1` → matching `"not integral: 1,1/2"`.
dense:
39. `locate_by_least_squares(parse_instructions(GADGET), "X")` → `Position(14, 12)`.
40. `locate_by_least_squares(parse_instructions(EXAMPLE1), "SHOVEL")` → `Position(10185, 13797)` (all three kinds in `dependencies_of` / `_dense_equation`).
41. `locate_by_least_squares(parse_instructions(GADGET), "R")` → `LookupError` matching `"R is not determined by 4 instructions"`.
42. `locate_by_least_squares(parse_instructions("A is at 1,2\nA is at 1,3"), "A")` → `ValueError` matching
    `"instructions contradict each other when locating A"` (only case for the `allclose` branch).
reference:
43. `locate_target(parse_instructions(EXAMPLE1), "SHOVEL")` → `Position(10185, 13797)`.
44. `locate_target(parse_instructions("A is +1,+0 from B\nB is +1,+0 from A\nA is at 5,5"), "B")` → `Position(6, 5)`
    (A's first instruction depends on B, which is being visited: the cycle `continue`).
45. `locate_target(parse_instructions("A is +1,+1 from U\nA is at 2,2"), "A")` → `Position(2, 2)` (U undefined:
    the `except LookupError: continue` branch).
46. `locate_target(parse_instructions("A is +1,+1 from U"), "A")` → `LookupError` matching `"no usable instruction locates A"`.
47. `generate_text(random.Random(seed))` for `seed in range(20)`: `parse_instructions` succeeds; exactly one line starts
    with `"X is between "`; exactly one line ends with `" from X"`; exactly one instruction has location `"X"`;
    `"SHOVEL" in locate_all(puzzle)`.
solve:
48. `solve.brute1(solve.parse(EXAMPLE1))` → `"10185,13797"`; `solve.brute2(solve.parse(GADGET))` → `"14,12"`.
49. `solve.parse(solve.gen(random.Random(0)))` returns a non-empty `tuple` of instructions.

### functional — `tests/test_functional.py` (literal text → `parse` → `part1` / `part2`, by hand)
1. `part1(parse("SHOVEL is at 3,4"))` → `"3,4"`.
2. `part1(parse("SHOVEL is -1,+2 from A\nA is at 5,5"))` → `"4,7"`.
3. `part1(parse("SHOVEL is between A and B\nA is at 0,0\nB is at 4,-6"))` → `"2,-3"`.
4. `part1(parse("SHOVEL is +0,+0 from NOWHERE\nSHOVEL is at 7,7"))` → `"7,7"` (noise instruction for the target).
5. `part1(parse("A is at 0,0"))` → `LookupError` matching `"SHOVEL cannot be located from 1 instructions"`
   (only case for part1's error branch).
6. `part1(parse("SHOVEL is between A and B\nA is at 0,0\nB is at 1,0"))` → `ValueError` matching
   `"midpoint of SHOVEL is not integral: 1,0"`.
7. `part2(parse("X is at 1,1"))` → `"1,1"`.
8. `part2(parse("A is +2,+0 from X\nX is between A and C\nC is at 0,0"))` → `"2,0"`; on the same puzzle `part1` →
   `LookupError` (no SHOVEL) and `"X" not in locate_all(puzzle)` (forward passes cannot locate the barrel).
9. `part2(parse("SHOVEL is at 3,4\nX is between SHOVEL and B\nB is at 5,6"))` → `"4,5"`; `part1` of it → `"3,4"`.
10. `part2(parse("A is at 1,1"))` → `LookupError` matching `"X is not determined by 1 instructions"`.
11. `part2(parse("X is at 1,1\nX is at 2,1"))` → `ValueError` matching `"instructions contradict each other"`.

### acceptance — nothing to plan
`answers.json` already holds example1.p1 = `"10185,13797"` and example2.p2 = `"14,12"`, the only examples the plan uses.

### property — `tests/test_property.py`
`seeds = st.integers(0, 2**32 - 1)`.
1. Differential: `seeds`, `max_examples=30`; `puzzle = parse(gen(random.Random(seed)))`; `part1(puzzle) == brute1(puzzle)`
   and `part2(puzzle) == brute2(puzzle)`.
2. Line-order independence: `st.permutations(EXAMPLE1.splitlines())`, `max_examples=30`; `part1(parse("\n".join(lines)))
   == "10185,13797"`; and `st.permutations(GADGET.splitlines())`, `max_examples=30`: `part2(...) == "14,12"`.
3. Round trip: `name = st.text(alphabet=string.ascii_uppercase, min_size=1, max_size=6)`, two names, `axis =
   st.integers(-10**6, 10**6)`, `max_examples=50`: `parse_instruction(f"{a} is at {format_position(p)}") == Fixed(a, p)` and
   `parse_instruction(f"{a} is {p.x:+d},{p.y:+d} from {b}") == Offset(a, b, p)`.
4. Translation: `seeds` plus `translation` (a `Position` with axes in −100..100), `max_examples=30`;
   build `translated` = the puzzle with every `Fixed` position translated (others unchanged); both
   `locate_all(translated)["SHOVEL"]` and `determined_position(translated, "X")` equal the originals plus `translation`.
5. Agreement of the two methods: `seeds`, `max_examples=20`; for every `location, position` in `locate_all(puzzle).items()`:
   `determined_position(puzzle, location) == position` (every forward-located location is determined).
6. Midpoint symmetry: `p` from two `st.integers(-1000, 1000)`, `half_gap` from two `st.integers(-1000, 1000)`, `q = Position(p.x + 2*gx,
   p.y + 2*gy)`, `max_examples=50`; `position_of(Midpoint("Z", "P", "Q"), {"P": p, "Q": q}) == position_of(Midpoint("Z", "Q", "P"),
   same) == Position(p.x + gx, p.y + gy)`.

### fuzz — `tests/test_fuzz.py`
Documented: `parse` either returns a `tuple` whose elements are all `Fixed | Offset | Midpoint`, or raises `ValueError`;
nothing else (no `IndexError`, `TypeError`, `KeyError`).
1. `st.text(alphabet="ABXSHOVEL isatfrombetweend+-0123456789,\n", max_size=60)`, `max_examples=50`.
2. `st.text(max_size=40)` (any unicode), `max_examples=50`.
3. Word-shaped: `st.lists(st.lists(st.sampled_from(["A", "X", "is", "at", "from", "between", "and", "+1,-1", "1,2",
   "1,2,3", "q"]), min_size=1, max_size=7).map(" ".join), min_size=1, max_size=5).map("\n".join)`, `max_examples=50`
   (reaches all three match arms and both error messages).

### component — `tests/test_component.py`
`locations/system.py`, `locations/locating.py`, `locations/reference.py` and `locations/dense.py` each combine several
functions with real logic.
1. system: `determined_position(parse_instructions(THIRDS), "X")` → `Position(2, 4)`; `(…, "A")` → `Position(1, 2)`;
   with `D is at 1,0` instead → `ValueError` matching `"position of X is not integral: 2/3,0"`.
2. locating: `locate_all(parse_instructions("SHOVEL is between M and N\nN is -2,-2 from M\nM is +2,+2 from O\nO is at 1,1"))`
   → `{"O": Position(1, 1), "M": Position(3, 3), "N": Position(1, 1), "SHOVEL": Position(2, 2)}` (listed in reverse
   dependency order: 4 passes).
3. reference: for `seed in range(10)`: `puzzle = parse_instructions(generate_text(random.Random(seed)))`;
   `locate_target(puzzle, "SHOVEL") == locate_all(puzzle)["SHOVEL"]`; `"X" not in locate_all(puzzle)`;
   `locate_target(puzzle, "X")` raises `LookupError` (the gadget needs the system).
4. dense: for `seed in range(10)`: `locate_by_least_squares(puzzle, "X") == determined_position(puzzle, "X")` and the
   same for `"SHOVEL"`.

### regression — not applicable: attempts.json has no rejected answers (both parts right first try)

### performance — not applicable: part 1 0.00 s, part 2 0.05 s on the real input; no slow-prone part

### contract — `tests/test_contract.py`
Add to `solution/` (predicates as named module-level functions next to the decorated function):
- `locations/locating.py`: `@deal.ensure(lambda _: known_are_named(_.instructions,
  _.result))` on `locate_all` (the lambda adapts deal's single-argument validator form), `known_are_named(instructions:
  Sequence[Instruction], known: Mapping[Location, Position]) -> bool` = every key of `known` is the `location` of
  some instruction.
- `locations/system.py`: `@deal.post(is_reduced_echelon)` on `eliminate`, `is_reduced_echelon(pivots: dict[Location,
  Equation]) -> bool` = for every `pivot, equation`: `equation.coefficients.get(pivot) == 1` and no other key of
  `equation.coefficients` is in `pivots`.
Cases:
1. `part1(parse(EXAMPLE1))` → `"10185,13797"` and `part2(parse(GADGET))` → `"14,12"` run under both contracts.
2. Predicates directly: `known_are_named(parse_instructions(EXAMPLE1), EXAMPLE1_KNOWN)` True,
   `known_are_named((), {"GHOST": Position(0, 0)})` False; `is_reduced_echelon(eliminate(map(equation_of,
   parse_instructions(GADGET))))` True, `is_reduced_echelon({"A": Equation({"A": F(2)}, (F(0), F(0)))})` False,
   `is_reduced_echelon({"A": Equation({"A": F(1), "B": F(1)}, (F(0), F(0))), "B": Equation({"B": F(1)}, (F(0), F(0)))})` False.
3. Ensure violation: monkeypatch `locating.known_are_named` with a predicate that returns False exactly when it gets
   the EXAMPLE1 instructions and `EXAMPLE1_KNOWN`; `locate_all(parse_instructions(EXAMPLE1))` →
   `deal.PostContractError` (`locate_all` cannot invent a location by itself).
4. Post violation: monkeypatch `system._normalised` to return its equation unscaled;
   `eliminate([Equation({"A": F(2)}, (F(0), F(0)))])` → `deal.PostContractError`.

### Coverage map (single-case branches)
- `_parse_position` wrong count: unit 5, 6 (+ fuzz). `parse_instruction` no arm: unit 7, 8 (+ fuzz 3).
- `_midpoint_of` odd x / odd y: unit 19 (+ functional 6 for x).
- `part1` LookupError: functional 5. `determined_position` not a pivot / not determined: unit 37 / 36, functional 10.
  Non-integral: unit 38, component 1.
- `eliminate` contradiction: unit 33, 34, functional 11. Redundant 0 = 0: unit 32.
- `reduce_equation` cancelled-before-turn: unit 30 only. `_reduced_by` both branches: unit 31.
- `dense` LookupError: unit 41; `allclose` ValueError: unit 42 only.
- `_DepthFirst.locate` cycle skip: unit 44; dependency LookupError skip: unit 45; nothing usable: unit 46.
- `reference._Generator` (all kinds, gadget, noise, `_fresh_locations` reserved skip once > 23 names): unit 47 over 20
  seeds + property 1 (30 seeds); `solve.gen`/`brute1`/`brute2`: unit 48, 49 and property 1.
