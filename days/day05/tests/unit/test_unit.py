"""Unit tests of parsing a button token into its record."""

import pytest

from days.day05.solution.buttons.model import (
    Append,
    Backspace,
    Button,
    Divide,
    Multiply,
    Octal,
    Replace,
)
from days.day05.solution.buttons.parsing import is_replace, parse_button, parse_divide, parse_numeric
from days.day05.tests.unit.cases_parse import REPLACE_TEXT
from days.day05.tests.unit.tables import table

pytestmark = pytest.mark.unit

FACTOR = 11
DIVISOR = 12


@pytest.mark.parametrize("row", table(REPLACE_TEXT))
def test_is_replace(row: tuple[str, ...]) -> None:
    """Only `A->B` with decimal digits on both sides is a replace token."""
    token, flag = row
    assert is_replace(token) is (flag == "yes")


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("3", Append("3")),
        ("007", Append("007")),
        ("*11", Multiply(FACTOR)),
        ("/7", Divide(7)),
        ("1->8", Replace("1", "8")),
        ("12->345", Replace("12", "345")),
        ("0->8", Replace("0", "8")),
        ("oct", Octal()),
        ("bksp", Backspace()),
    ],
)
def test_parse_button(token: str, expected: Button) -> None:
    """Each token parses to the record of its kind, with numbers parsed once."""
    assert parse_button(token) == expected


@pytest.mark.parametrize(
    ("token", "expected"),
    [("42", Append("42")), ("*0", Multiply(0)), ("/12", Divide(DIVISOR))],
)
def test_parse_numeric(token: str, expected: Append | Multiply | Divide) -> None:
    """Digits append, `*` multiplies and `/` divides."""
    assert parse_numeric(token) == expected


def test_parse_divide_keeps_the_divisor() -> None:
    """A non-zero divisor is parsed to its integer."""
    assert parse_divide("/09") == Divide(9)


@pytest.mark.parametrize("bad_token", ["abc", "", "-3", "octa", "1->2->3", "*", "/"])
def test_unknown_token_is_rejected(bad_token: str) -> None:
    """Unknown tokens raise a ValueError naming the token and the expectation."""
    with pytest.raises(ValueError, match="expected") as raised:
        parse_button(bad_token)
    assert repr(bad_token) in str(raised.value)
