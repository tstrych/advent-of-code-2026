"""Day DD entry point — see output/PLAN.md.

Contract (tools/verify/run.py and aoc-check rely on these module-level names):
  parse(text: str) -> Puzzle      raw input -> typed structure; set the `Puzzle` alias below to its shape
  part1(puzzle) / part2(puzzle)   -> Answer (int or str); return None while the part is not implemented
Optional, for hard parts:
  brute1/brute2(puzzle, **kw)     slow-but-obviously-correct reference; aoc-check --diff compares it to partN
  gen(rng: random.Random) -> str  random SMALL input text for the diff test
  keyword params                  e.g. def part2(puzzle: Puzzle, steps: int = 10**9) so aoc-scale can time
                                  steps=1e3, 2e3, 4e3, ... and fit the exponent
Style: explicit imports (`from lib.search import bfs`, `from lib.grid import grid`), full type hints, descriptive names,
named constants instead of magic numbers, small single-purpose functions, no `#` comments.
Reshape `Puzzle` to the parsed structure, e.g. list[tuple[int, int]] or tuple[Grid, int, int].
NOT_IMPLEMENTED (None) is reported by the tools as "not done yet".
"""

from lib.parsing import lines

type Puzzle = list[str]
type Answer = int | str | None
NOT_IMPLEMENTED: Answer = None


def parse(text: str) -> Puzzle:
    """Turn the raw puzzle input into the structure both parts work on."""
    return lines(text)


def part1(puzzle: Puzzle) -> Answer:
    """Answer for part 1."""
    return NOT_IMPLEMENTED


def part2(puzzle: Puzzle) -> Answer:
    """Answer for part 2."""
    return NOT_IMPLEMENTED
