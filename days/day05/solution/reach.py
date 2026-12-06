"""Reachability over button presses."""

from collections.abc import Callable
from functools import partial

import deal

from days.day05.solution.buttons.model import Button
from days.day05.solution.buttons.pressing import press, press_capped

type Pressing = Callable[[int, Button], int]
type Screens = set[int]


def expand(frontier: Screens, buttons: tuple[Button, ...], seen: Screens, pressing: Pressing) -> Screens:
    """Screens one press away from the frontier that are not yet seen."""
    pressed: Screens = {pressing(screen, button) for screen in frontier for button in buttons}
    return pressed - seen


def reachable(start: int, buttons: tuple[Button, ...], presses: int) -> frozenset[int]:
    """All distinct values reachable from start with at most `presses` presses."""
    seen: Screens = {start}
    frontier: Screens = {start}
    for _ in range(presses):
        frontier = expand(frontier, buttons, seen, press)
        seen |= frontier
    return frozenset(seen)


def start_within_ceiling(start: int, _buttons: tuple[Button, ...], ceiling: int) -> bool:
    """The precondition of reachable_capped: the start fits on the screen."""
    return 0 <= start <= ceiling


def bounded_by_ceiling(start: int, _buttons: tuple[Button, ...], ceiling: int, **returned: frozenset[int]) -> bool:
    """The postcondition of reachable_capped: the start is reachable and nothing exceeds the ceiling.

    deal passes the returned screens as the keyword `result`.
    """
    screens = returned["result"]
    return start in screens and max(screens) <= ceiling


def fill_capped(start: int, buttons: tuple[Button, ...], ceiling: int) -> frozenset[int]:
    """Fixpoint of capped presses from start."""
    capped = partial(press_capped, ceiling=ceiling)
    seen: Screens = {start}
    frontier: Screens = {start}
    while frontier:
        frontier = expand(frontier, buttons, seen, capped)
        seen |= frontier
    return frozenset(seen)


@deal.pre(start_within_ceiling)
@deal.ensure(bounded_by_ceiling)
def reachable_capped(start: int, buttons: tuple[Button, ...], ceiling: int) -> frozenset[int]:
    """All values reachable with any number of presses when results above ceiling are ignored."""
    return fill_capped(start, buttons, ceiling)
