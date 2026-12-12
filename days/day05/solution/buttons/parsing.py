"""Parsing button tokens: the bracketed line and each token inside it."""

from days.day05.solution.buttons.model import (
    Append,
    Backspace,
    Button,
    Divide,
    Multiply,
    Octal,
    Replace,
)
from days.day05.solution.constants import (
    BACKSPACE_NAME,
    CLOSE_BRACKET,
    DIVIDE_PREFIX,
    MULTIPLY_PREFIX,
    OCTAL_NAME,
    OPEN_BRACKET,
    REPLACE_ARROW,
)


def is_replace(token: str) -> bool:
    """Whether the token is `A->B` with both sides non-empty decimal digits."""
    old, _, new = token.partition(REPLACE_ARROW)
    return old.isdecimal() and new.isdecimal()


def parse_divide(token: str) -> Divide:
    """A `/A` token, whose divisor must not be zero."""
    divisor = int(token[1:])
    if divisor == 0:
        message = f"zero divisor in {token!r}, expected [/A] with A greater than 0"
        raise ValueError(message)
    return Divide(divisor=divisor)


def parse_numeric(token: str) -> Append | Multiply | Divide:
    """A `*A`, `/A` or `A` token; anything else is an unknown button."""
    operand = token[1:]
    if token.startswith(MULTIPLY_PREFIX) and operand.isdecimal():
        return Multiply(factor=int(operand))
    if token.startswith(DIVIDE_PREFIX) and operand.isdecimal():
        return parse_divide(token)
    if token.isdecimal():
        return Append(digits=token)
    message = f"unknown button {token!r}, expected [A], [*A], [/A], [A->B], [oct] or [bksp]"
    raise ValueError(message)


def parse_button(token: str) -> Button:
    """Parse one button token written without its brackets."""
    if token == OCTAL_NAME:
        return Octal()
    if token == BACKSPACE_NAME:
        return Backspace()
    if is_replace(token):
        old_digits, new_digits = token.split(REPLACE_ARROW, 1)
        return Replace(old_digits=old_digits, new_digits=new_digits)
    return parse_numeric(token)


def strip_brackets(token: str) -> str:
    """Remove the surrounding square brackets from a button token."""
    if not (token.startswith(OPEN_BRACKET) and token.endswith(CLOSE_BRACKET)):
        message = f"bad button token {token!r}, expected it wrapped in [ ]"
        raise ValueError(message)
    return token[1:-1]


def parse_buttons(text: str) -> tuple[Button, ...]:
    """Parse a whitespace-separated line of bracketed button tokens."""
    return tuple(parse_button(strip_brackets(token)) for token in text.split())
