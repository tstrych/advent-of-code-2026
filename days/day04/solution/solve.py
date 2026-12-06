"""Day 04: shortest barcode period per line (part 1) and of all lines joined (part 2)."""

from days.day04.solution.period import shortest_period
from lib.answer import Answer
from lib.parsing import lines

type Puzzle = list[str]


def parse(text: str) -> Puzzle:
    """Split the input into one barcode per line."""
    return lines(text)


def part1(puzzle: Puzzle) -> Answer:
    """Sum of the shortest period of every barcode."""
    return sum(shortest_period(barcode) for barcode in puzzle)


def part2(puzzle: Puzzle) -> Answer:
    """Shortest period of all barcodes joined into one."""
    barcode = "".join(puzzle)
    return shortest_period(barcode)
