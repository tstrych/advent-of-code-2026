"""Tests for the colour cycle and distance rule."""

from collections import Counter
from typing import Final
from unittest import TestCase

from days.day02.solution.colors import (
    Color,
    color_of,
    distance,
    farthest_available,
    greedy_order,
    total_distance,
)
from days.day02.solution.constants import CYCLE_LENGTH

WORKED_PROGRAM: Final = "obbvb"
WORKED_DISTANCE: Final = 16
GREEDY_PROGRAM: Final = "vrvbvg"
GREEDY_ORDER: Final = "rvvvbg"


class ColorsTest(TestCase):
    """Small cases from the plan."""

    def test_color_of_follows_strip_order(self) -> None:
        """Letters map to colours in the order of the strip."""
        colors = tuple(color_of(letter) for letter in "roygbv")
        self.assertEqual(colors, tuple(Color))

    def test_color_of_rejects_unknown_letter(self) -> None:
        """An unknown letter is reported in the error."""
        with self.assertRaisesRegex(ValueError, "'x'"):
            color_of("x")

    def test_same_color_is_a_full_cycle_away(self) -> None:
        """The next waypoint of the same colour is strictly ahead."""
        self.assertEqual(distance(Color.VIOLET, Color.VIOLET), CYCLE_LENGTH)

    def test_distance_wraps_around(self) -> None:
        """Moving to an earlier colour wraps past the end of the cycle."""
        steps = distance(Color.VIOLET, Color.BLUE)
        self.assertEqual(steps, CYCLE_LENGTH - 1)

    def test_total_distance_of_worked_example(self) -> None:
        """The robot starts on red and sums every move."""
        program = tuple(color_of(letter) for letter in WORKED_PROGRAM)
        self.assertEqual(total_distance(program), WORKED_DISTANCE)


class GreedyOrderTest(TestCase):
    """Small cases for the greedy reordering."""

    def test_farthest_available_skips_used_up_colors(self) -> None:
        """A colour with no letters left is never picked."""
        remaining = Counter({Color.RED: 0, Color.YELLOW: 1, Color.BLUE: 1})
        self.assertEqual(farthest_available(Color.RED, remaining), Color.BLUE)

    def test_farthest_available_rejects_empty_counts(self) -> None:
        """Running out of colours is reported with the current colour."""
        with self.assertRaisesRegex(ValueError, "RED"):
            farthest_available(Color.RED, Counter())

    def test_greedy_order_of_worked_example(self) -> None:
        """The program is rearranged to move as far as possible each time."""
        program = tuple(color_of(letter) for letter in GREEDY_PROGRAM)
        expected = tuple(color_of(letter) for letter in GREEDY_ORDER)
        self.assertEqual(greedy_order(program), expected)
