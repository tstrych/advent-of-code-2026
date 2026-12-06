"""Tests for button parsing."""

import pytest

from days.day05.solution.buttons.parsing import parse_button, parse_buttons, strip_brackets

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("token", ["x", "*", "/", "*x", "/a", "²", "->", "1->", "->5", "a->b"])
def test_unknown_button_is_rejected(token: str) -> None:
    """A token matching no button kind names the token."""
    with pytest.raises(ValueError, match="unknown button"):
        parse_button(token)


def test_zero_divisor_is_rejected() -> None:
    """A divide by zero is refused at parse time, naming the token."""
    with pytest.raises(ValueError, match="zero divisor in '/0'"):
        parse_button("/0")


def test_unbracketed_token_is_rejected() -> None:
    """A token without surrounding brackets names the token."""
    with pytest.raises(ValueError, match="bad button token '3'"):
        strip_brackets("3")


def test_parse_buttons_reads_a_bracketed_line() -> None:
    """Each bracketed token becomes one button, in order."""
    assert parse_buttons("[5] [*3]") == (parse_button("5"), parse_button("*3"))
