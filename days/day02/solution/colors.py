"""Colour cycle of the waypoint strip and the forward distance rule."""

from collections import Counter
from collections.abc import Sequence
from enum import IntEnum
from itertools import pairwise
from typing import Final


class Color(IntEnum):
    """Waypoint colours, numbered in the order the strip repeats them."""

    RED = 0
    ORANGE = 1
    YELLOW = 2
    GREEN = 3
    BLUE = 4
    VIOLET = 5


type ColorCounts = Counter[Color]

COLOR_LETTERS: Final = "roygbv"
CYCLE_LENGTH: Final = len(Color)
START: Final = Color.RED


def color_of(letter: str) -> Color:
    """Translate a program letter into its colour."""
    position = COLOR_LETTERS.find(letter)
    if position < 0:
        raise ValueError(
            f"unknown colour letter {letter!r}, expected one of {COLOR_LETTERS!r}",
        )
    return Color(position)


def distance(current: Color, target: Color) -> int:
    """Steps to the next waypoint of the target colour, strictly ahead."""
    return (target - current - 1) % CYCLE_LENGTH + 1


def farthest_available(current: Color, remaining: ColorCounts) -> Color:
    """Pick the remaining colour that lies farthest ahead of the current one."""
    available = [color for color in Color if remaining[color] > 0]
    if not available:
        raise ValueError(f"no colours remaining to move from {current.name}")
    return max(available, key=lambda color: distance(current, color))


def greedy_order(
    program: Sequence[Color],
    start: Color = START,
) -> tuple[Color, ...]:
    """Rearrange the program to always move as far as possible next."""
    remaining = Counter(program)
    current = start
    order: list[Color] = []
    for _ in program:
        current = farthest_available(current, remaining)
        remaining[current] -= 1
        order.append(current)
    return tuple(order)


def total_distance(program: Sequence[Color], start: Color = START) -> int:
    """Distance travelled while visiting every colour of the program."""
    moves = pairwise((start, *program))
    return sum(distance(current, target) for current, target in moves)
