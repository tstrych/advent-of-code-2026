"""Functional tests: hand-computed answers on literal button lines."""

import pytest

from days.day05.solution import solve
from days.day05.solution.buttons.model import Button, ButtonKind

pytestmark = pytest.mark.functional

APPEND_MULTIPLY_SUM = 172
OCTAL_SUM = 976


@pytest.mark.parametrize(
    ("text", "part1", "part2"),
    [
        ("[5]", 615, 6170),
        ("[0->8]", 8, 8),
        ("[9]", 1107, 11106),
        ("[bksp]", 0, 0),
        ("", 0, 0),
    ],
)
def test_hand_computed_answers(text: str, part1: int, part2: int) -> None:
    """Both parts match the hand-computed sums."""
    puzzle = solve.parse(text)
    assert solve.part1(puzzle) == part1
    assert solve.part2(puzzle) == part2


def test_append_and_multiply_part1() -> None:
    """Appending one and doubling reach the hand-listed values."""
    assert solve.part1(solve.parse("[1] [*2]")) == APPEND_MULTIPLY_SUM


def test_octal_part1() -> None:
    """Octal of 77 reads as 115."""
    assert solve.part1(solve.parse("[7] [oct]\n")) == OCTAL_SUM


def test_parse_empty_is_empty_tuple() -> None:
    """No text means no buttons."""
    assert solve.parse("") == ()


def test_parse_any_whitespace() -> None:
    """Tabs, spaces and newlines all separate tokens."""
    expected = (Button(ButtonKind.APPEND, "5", "5"), Button(ButtonKind.MULTIPLY, "3", "*3"))
    assert solve.parse("  [5]\t[*3]\n\n") == expected


@pytest.mark.parametrize("text", ["5", "[5", "5]"])
def test_parse_requires_brackets(text: str) -> None:
    """A token missing a bracket raises a ValueError mentioning the brackets."""
    with pytest.raises(ValueError, match=r"\[ \]"):
        solve.parse(text)


def test_parse_rejects_unknown_button() -> None:
    """An unknown token inside brackets raises a ValueError."""
    with pytest.raises(ValueError, match="unknown button"):
        solve.parse("[x]")
