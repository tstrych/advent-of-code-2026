"""Contract tests of reachable_capped."""

import deal
import pytest

from days.day05.solution import solve
from days.day05.solution.buttons.model import Button
from days.day05.solution.constants import DISPLAY_MAX
from days.day05.solution.reach import bounded_by_ceiling, reachable_capped, start_within_ceiling
from days.day05.tests.unit.tables import numbers

pytestmark = pytest.mark.contract

EXAMPLE_LINE = "[9] [*9] [/2] [1->9] [oct] [bksp]"
EXAMPLE_PART2 = 35332647
OVERSHOOT_CEILING = 5
HIGH_START = 10


def overshoot(start: int, buttons: tuple[Button, ...], ceiling: int) -> frozenset[int]:
    """Return a set that breaks the ceiling."""
    return frozenset((start, ceiling + len(buttons) + 1))


def test_example_runs_under_contract() -> None:
    """Part 2 on the example passes both contracts."""
    assert solve.part2(solve.parse(EXAMPLE_LINE)) == EXAMPLE_PART2


def test_small_case_runs_under_contract() -> None:
    """A single nine button passes both contracts."""
    assert reachable_capped(0, solve.parse("[9]"), DISPLAY_MAX) == numbers("0 9 99 999 9999")


def test_precondition_predicate() -> None:
    """A start within the ceiling is valid; one above is not."""
    assert start_within_ceiling(0, (), DISPLAY_MAX)
    assert not start_within_ceiling(HIGH_START, (), OVERSHOOT_CEILING)


def test_precondition_violation() -> None:
    """A start above the ceiling raises a PreContractError."""
    with pytest.raises(deal.PreContractError):
        reachable_capped(HIGH_START, (), OVERSHOOT_CEILING)


def test_postcondition_violation() -> None:
    """A result above the ceiling raises a PostContractError."""
    checked = deal.ensure(bounded_by_ceiling)(overshoot)
    with pytest.raises(deal.PostContractError):
        checked(0, (), OVERSHOOT_CEILING)
