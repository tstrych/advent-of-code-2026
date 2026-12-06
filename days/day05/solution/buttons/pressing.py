"""Pressing a button on the microwave screen."""

from days.day05.solution.buttons.model import (
    Append,
    Backspace,
    Button,
    Divide,
    Multiply,
    Octal,
    Replace,
)
from days.day05.solution.constants import DECIMAL_BASE, OCTAL_FORMAT


def press(screen: int, button: Button) -> int:
    """Return the screen value after pressing the button."""
    match button:
        case Append(digits=digits):
            new_screen = int(f"{screen}{digits}")
        case Multiply(factor=factor):
            new_screen = screen * factor
        case Divide(divisor=divisor):
            new_screen = screen // divisor
        case Replace(old_digits=old_digits, new_digits=new_digits):
            new_screen = int(str(screen).replace(old_digits, new_digits))
        case Octal():
            new_screen = int(format(screen, OCTAL_FORMAT))
        case Backspace():
            new_screen = screen // DECIMAL_BASE
    return new_screen


def press_capped(screen: int, button: Button, ceiling: int) -> int:
    """Press the button; a result above the ceiling leaves the screen unchanged."""
    pressed = press(screen, button)
    if pressed > ceiling:
        return screen
    return pressed
