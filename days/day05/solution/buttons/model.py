"""Microwave button model."""

from dataclasses import dataclass
from enum import Enum, auto


class ButtonKind(Enum):
    """The six kinds of button."""

    APPEND = auto()
    MULTIPLY = auto()
    DIVIDE = auto()
    REPLACE = auto()
    OCTAL = auto()
    BACKSPACE = auto()


@dataclass(frozen=True)
class Button:
    """A button: its kind, operand text and replacement text."""

    kind: ButtonKind
    operand: str
    replacement: str
