"""Day DD entry point — see output/PLAN.md.

Contract (tools/verify/run.py and advent-of-code-check rely on these module-level names):
  parse(text: str) -> Puzzle      raw input -> typed structure; set the `Puzzle` alias below to its shape
  part1(puzzle) / part2(puzzle)   -> Answer (int or str); raise NotImplementedError while the part is not done
Optional, for hard parts:
  brute1/brute2(puzzle, **kw)     slow-but-obviously-correct reference; advent-of-code-check --diff compares it to partN
  gen(rng: random.Random) -> str  random SMALL input text for the diff test
  keyword params                  e.g. def part2(puzzle: Puzzle, steps: int = 10**9) so advent-of-code-measure-scaling
                                  can time steps=1e3, 2e3, 4e3, ... and fit the exponent
Style: explicit imports (`from lib.search import bfs`, `from lib.grid import grid`), full type hints, descriptive names,
small single-purpose functions, no `#` comments, no `None` (concrete defaults, specific exceptions instead). Named
puzzle constants live in solution/constants.py (UPPER_CASE, immutable), never at module level elsewhere. Reshape
`Puzzle` to the parsed structure, e.g. list[tuple[int, int]] or tuple[Grid, int, int]. A part raising
NotImplementedError is reported by the tools as TODO ("not done yet").
"""

from lib.answer import Answer
from lib.parsing import lines

type Puzzle = list[str]


def parse(text: str) -> Puzzle:
    """Turn the raw puzzle input into the structure both parts work on."""
    return lines(text)


def part1(puzzle: Puzzle) -> Answer:
    """Answer for part 1."""
    raise NotImplementedError(f"part 1 is not implemented yet ({len(puzzle)} lines parsed)")


def part2(puzzle: Puzzle) -> Answer:
    """Answer for part 2."""
    raise NotImplementedError(f"part 2 is not implemented yet ({len(puzzle)} lines parsed)")
