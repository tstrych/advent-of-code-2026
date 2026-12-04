"""Day 02 entry point — see output/PLAN.md."""

from days.day02.solution.colors import (
    Color,
    color_of,
    greedy_order,
    total_distance,
)

type Puzzle = tuple[Color, ...]
type Answer = int | str | None


def parse(text: str) -> Puzzle:
    """Turn the single line of colour letters into a program."""
    return tuple(color_of(letter) for letter in text.strip())


def part1(puzzle: Puzzle) -> Answer:
    """Total distance travelled while running the program."""
    return total_distance(puzzle)


def part2(puzzle: Puzzle) -> Answer:
    """Total distance after greedily reordering the program."""
    return total_distance(greedy_order(puzzle))
