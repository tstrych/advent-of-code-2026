"""Day DD — see PLAN.md. Contract: parse(text) -> data; partN(data, **kw) -> answer (None = TODO).
Optional for part 2 work:
  bruteN(data)  slow-but-obviously-correct reference (check.py --diff compares it to partN)
  gen(rng)      random SMALL input text for the diff test
  kw params     e.g. part2(data, steps=10**9) so scale.py can time steps=1e3,2e3,4e3...
"""

from lib.aoc import *  # noqa: F403


def parse(text: str):
    return lines(text)  # noqa: F405


def part1(data):
    return None


def part2(data):
    return None
