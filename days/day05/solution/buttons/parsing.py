"""Parsing button tokens: the bracketed line and each token inside it."""

from days.day05.solution.buttons.model import Button, ButtonKind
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


def is_symbolic(token: str) -> bool:
    """Whether the token is oct, bksp or a well-formed replace."""
    return token in {OCTAL_NAME, BACKSPACE_NAME} or is_replace(token)


def classify_symbolic(token: str) -> ButtonKind:
    """Kind of an oct, bksp or replace token."""
    if token == OCTAL_NAME:
        return ButtonKind.OCTAL
    if token == BACKSPACE_NAME:
        return ButtonKind.BACKSPACE
    return ButtonKind.REPLACE


def classify_divide(token: str) -> ButtonKind:
    """Kind of a `/A` token, whose divisor must not be zero."""
    if int(token[1:]) == 0:
        message = f"zero divisor in {token!r}, expected [/A] with A greater than 0"
        raise ValueError(message)
    return ButtonKind.DIVIDE


def classify(token: str) -> ButtonKind:
    """Decide which kind of button a bracket-free token describes."""
    if is_symbolic(token):
        return classify_symbolic(token)
    if token.startswith(MULTIPLY_PREFIX) and token[1:].isdecimal():
        return ButtonKind.MULTIPLY
    if token.startswith(DIVIDE_PREFIX) and token[1:].isdecimal():
        return classify_divide(token)
    if token.isdecimal():
        return ButtonKind.APPEND
    message = f"unknown button {token!r}, expected [A], [*A], [/A], [A->B], [oct] or [bksp]"
    raise ValueError(message)


def operands(kind: ButtonKind, token: str) -> tuple[str, str]:
    """Split a token into operand text and replacement text."""
    if kind is ButtonKind.REPLACE:
        old, new = token.split(REPLACE_ARROW, 1)
        return old, new
    if kind in {ButtonKind.MULTIPLY, ButtonKind.DIVIDE}:
        return token[1:], token
    return token, token


def parse_button(token: str) -> Button:
    """Parse one button token written without its brackets."""
    kind = classify(token)
    operand, replacement = operands(kind, token)
    return Button(kind, operand, replacement)


def strip_brackets(token: str) -> str:
    """Remove the surrounding square brackets from a button token."""
    if not (token.startswith(OPEN_BRACKET) and token.endswith(CLOSE_BRACKET)):
        message = f"bad button token {token!r}, expected it wrapped in [ ]"
        raise ValueError(message)
    return token[1:-1]


def parse_buttons(text: str) -> tuple[Button, ...]:
    """Parse a whitespace-separated line of bracketed button tokens."""
    return tuple(parse_button(strip_brackets(token)) for token in text.split())
