"""Day 05 entry point — see output/PLAN.md."""

from days.day05.solution.buttons.model import Button
from days.day05.solution.buttons.parsing import parse_buttons
from days.day05.solution.constants import DISPLAY_MAX, PART1_PRESSES
from days.day05.solution.reach import reachable, reachable_capped
from lib.answer import Answer

type Puzzle = tuple[Button, ...]


def parse(text: str) -> Puzzle:
    """Turn the button line into buttons."""
    return parse_buttons(text)


def part1(puzzle: Puzzle) -> Answer:
    """Sum of distinct values reachable with at most three presses."""
    return sum(reachable(0, puzzle, PART1_PRESSES))


def part2(puzzle: Puzzle) -> Answer:
    """Sum of distinct values reachable with any presses on a four-digit screen."""
    return sum(reachable_capped(0, puzzle, DISPLAY_MAX))
