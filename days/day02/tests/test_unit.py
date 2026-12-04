"""Unit tests for the colour helpers."""

from collections import Counter
from typing import Final

import pytest

from days.day02.solution.colors import (
    Color,
    color_of,
    distance,
    farthest_available,
    greedy_order,
    total_distance,
)
from days.day02.solution.constants import COLOR_LETTERS

pytestmark = pytest.mark.unit

WORKED_PROGRAM: Final = "obbvb"
WORKED_DISTANCE: Final = 16
SHORT_PROGRAM: Final = "ob"


def program_of(letters: str) -> tuple[Color, ...]:
    """Translate letters into a program."""
    return tuple(color_of(letter) for letter in letters)


class TestColorOf:
    """Letters to colours."""

    @pytest.mark.parametrize(
        ("letter", "color"),
        list(zip(COLOR_LETTERS, Color, strict=True)),
    )
    def test_each_letter(self, letter: str, color: Color) -> None:
        """Every letter maps to its colour."""
        assert color_of(letter) is color

    def test_reports_unknown_letter(self) -> None:
        """The error names the letter and the allowed ones."""
        with pytest.raises(ValueError, match=f"'x'.*{COLOR_LETTERS}"):
            color_of("x")

    def test_is_case_sensitive(self) -> None:
        """Upper case letters are rejected."""
        with pytest.raises(ValueError, match="'R'"):
            color_of("R")


class TestDistances:
    """Single moves and whole programs."""

    @pytest.mark.parametrize(
        ("current", "target", "steps"),
        [
            (Color.RED, Color.ORANGE, 1),
            (Color.RED, Color.BLUE, 4),
            (Color.RED, Color.RED, 6),
            (Color.ORANGE, Color.RED, 5),
            (Color.VIOLET, Color.RED, 1),
            (Color.VIOLET, Color.BLUE, 5),
            (Color.BLUE, Color.ORANGE, 3),
            (Color.YELLOW, Color.ORANGE, 5),
        ],
    )
    def test_distance_table(
        self,
        current: Color,
        target: Color,
        steps: int,
    ) -> None:
        """Distances are counted strictly forward."""
        assert distance(current, target) == steps

    def test_total_of_empty_program(self) -> None:
        """Nothing to visit means no travel."""
        assert total_distance(()) == 0

    def test_total_of_single_letter(self) -> None:
        """A single move starts from red."""
        assert total_distance((Color.RED,)) == 6
        assert total_distance((Color.ORANGE,)) == 1

    def test_total_of_worked_example(self) -> None:
        """The worked example sums every move."""
        assert total_distance(program_of(WORKED_PROGRAM)) == WORKED_DISTANCE

    def test_total_with_custom_start(self) -> None:
        """The start colour can be chosen."""
        assert total_distance((Color.ORANGE,), start=Color.VIOLET) == 2


class TestFarthestAvailable:
    """Choosing the next colour."""

    def test_prefers_larger_distance(self) -> None:
        """The farther of two colours wins."""
        remaining = Counter({Color.YELLOW: 1, Color.BLUE: 1})
        assert farthest_available(Color.RED, remaining) == Color.BLUE

    def test_prefers_same_color(self) -> None:
        """The current colour is a whole cycle away."""
        remaining = Counter({Color.ORANGE: 1, Color.RED: 3})
        assert farthest_available(Color.ORANGE, remaining) == Color.ORANGE

    def test_skips_zero_counts(self) -> None:
        """Used up colours are ignored."""
        remaining = Counter({Color.RED: 0, Color.YELLOW: 2})
        assert farthest_available(Color.GREEN, remaining) == Color.YELLOW

    def test_rejects_empty_counts(self) -> None:
        """An empty multiset is reported with the current colour."""
        with pytest.raises(ValueError, match="RED"):
            farthest_available(Color.RED, Counter())

    def test_keeps_argument(self) -> None:
        """The counts are not mutated."""
        remaining = Counter({Color.BLUE: 2})
        farthest_available(Color.RED, remaining)
        assert remaining == Counter({Color.BLUE: 2})


class TestGreedyOrder:
    """Reordering whole programs."""

    def test_empty_program(self) -> None:
        """An empty program stays empty."""
        assert greedy_order(()) == ()

    @pytest.mark.parametrize(
        ("letters", "ordered"),
        [
            ("rybryb", "rrbbyy"),
            ("vrvbvg", "rvvvbg"),
            (SHORT_PROGRAM, "bo"),
        ],
    )
    def test_examples(self, letters: str, ordered: str) -> None:
        """Programs are rearranged to move as far as possible."""
        assert greedy_order(program_of(letters)) == program_of(ordered)

    def test_custom_start(self) -> None:
        """The start colour changes the order."""
        program = program_of(SHORT_PROGRAM)
        assert greedy_order(program, start=Color.ORANGE) == program

    def test_keeps_argument(self) -> None:
        """The input list is not mutated."""
        program = [Color.ORANGE, Color.BLUE]
        greedy_order(program)
        assert program == [Color.ORANGE, Color.BLUE]
