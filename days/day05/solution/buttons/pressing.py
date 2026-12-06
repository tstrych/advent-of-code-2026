"""Pressing a button on the microwave screen."""

from days.day05.solution.buttons.model import Button, ButtonKind
from days.day05.solution.constants import DECIMAL_BASE, OCTAL_FORMAT


def press(screen: int, button: Button) -> int:
    """Return the screen value after pressing the button."""
    match button.kind:
        case ButtonKind.APPEND:
            new_screen = int(str(screen) + button.operand)
        case ButtonKind.MULTIPLY:
            new_screen = screen * int(button.operand)
        case ButtonKind.DIVIDE:
            new_screen = screen // int(button.operand)
        case ButtonKind.REPLACE:
            new_screen = int(str(screen).replace(button.operand, button.replacement))
        case ButtonKind.OCTAL:
            new_screen = int(format(screen, OCTAL_FORMAT))
        case ButtonKind.BACKSPACE:
            new_screen = screen // DECIMAL_BASE
    return new_screen


def press_capped(screen: int, button: Button, ceiling: int) -> int:
    """Press the button; a result above the ceiling leaves the screen unchanged."""
    pressed = press(screen, button)
    if pressed > ceiling:
        return screen
    return pressed
