"""Day 02 — distance a robot travels along a repeating six-colour track."""

from collections import Counter
from enum import Enum
from itertools import pairwise


class Colour(Enum):
    """Waypoint colours, declared in track order."""

    RED = "r"
    ORANGE = "o"
    YELLOW = "y"
    GREEN = "g"
    BLUE = "b"
    VIOLET = "v"


type Program = tuple[Colour, ...]
type Puzzle = Program
type Answer = int | str | None

COLOUR_ORDER: tuple[Colour, ...] = tuple(Colour)
COLOUR_LETTERS = "".join(colour.value for colour in COLOUR_ORDER)
CYCLE_LENGTH = len(COLOUR_ORDER)
START = Colour.RED


def parse_colour(letter: str) -> Colour:
    """Map one program letter to its colour."""
    if letter not in COLOUR_LETTERS:
        message = f"unknown colour {letter!r}, expected one of {COLOUR_LETTERS!r}"
        raise ValueError(message)
    return Colour(letter)


def parse(text: str) -> Puzzle:
    """Turn the program string into a tuple of colours."""
    return tuple(parse_colour(letter) for letter in text.strip())


def colour_index(colour: Colour) -> int:
    """Position of a colour within one cycle of the track."""
    return COLOUR_ORDER.index(colour)


def step_distance(here: Colour, target: Colour) -> int:
    """Distance to the next waypoint of the target colour, strictly ahead."""
    return (colour_index(target) - colour_index(here) - 1) % CYCLE_LENGTH + 1


def travel_distance(program: Program, start: Colour) -> int:
    """Total distance walked when following the program from the start colour."""
    moves = pairwise((start, *program))
    return sum(step_distance(here, target) for here, target in moves)


def preference_order(here: Colour) -> tuple[Colour, ...]:
    """All colours, from the longest step away from here to the shortest."""
    here_index = colour_index(here)
    offsets = range(CYCLE_LENGTH)
    return tuple(COLOUR_ORDER[(here_index - offset) % CYCLE_LENGTH] for offset in offsets)


def best_available(here: Colour, remaining: Counter[Colour]) -> Colour:
    """Unused colour giving the longest step from here."""
    return next(colour for colour in preference_order(here) if remaining[colour] > 0)


def greedy_order(program: Program, start: Colour) -> Program:
    """Reorder the program, always taking the longest possible next step."""
    remaining = Counter(program)
    here = start
    order: list[Colour] = []
    for _ in program:
        here = best_available(here, remaining)
        remaining[here] -= 1
        order.append(here)
    return tuple(order)


def part1(puzzle: Puzzle) -> Answer:
    """Total distance travelled starting on a red waypoint."""
    return travel_distance(puzzle, START)


def part2(puzzle: Puzzle) -> Answer:
    """Total distance travelled after greedily reordering the program."""
    return travel_distance(greedy_order(puzzle, START), START)
