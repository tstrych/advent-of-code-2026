"""Contract tests of the wiring and distance functions."""

import deal
import pytest

from days.day06.solution import solve
from days.day06.solution.panel.distances import centre_is_wired, distances_from, start_is_wired
from days.day06.solution.panel.wiring import Light, Wiring, is_symmetric
from days.day06.tests.grids import CENTRE, SQUARE, SQUARE_WIRING, UNKNOWN

pytestmark = pytest.mark.contract


def one_way(text: str) -> Wiring:
    """A broken parser that forgets the way back."""
    return {len(text): frozenset((2,)), 2: frozenset()}


def far_light(wiring: Wiring) -> Light:
    """A broken centre finder naming a light that is not wired."""
    return len(wiring) + UNKNOWN


def test_solutions_run_under_contracts() -> None:
    """Valid manuals satisfy every contract."""
    assert solve.part1(solve.parse(SQUARE)) == CENTRE
    placed = solve.parse(f"{SQUARE}\n1@10,20\n3@10,22\n7@12,20\n9@?\n")
    assert solve.part2(placed) == "12,22"


def test_symmetry_predicate() -> None:
    """Only two-way wirings pass."""
    assert is_symmetric(SQUARE_WIRING)
    assert not is_symmetric({1: frozenset((2,)), 2: frozenset()})


def test_light_predicates() -> None:
    """Start and centre must be wired lights."""
    assert start_is_wired(SQUARE_WIRING, 1)
    assert not start_is_wired(SQUARE_WIRING, UNKNOWN)
    assert centre_is_wired(SQUARE_WIRING, result=CENTRE)
    assert not centre_is_wired(SQUARE_WIRING, result=UNKNOWN)


def test_distances_from_unknown_start() -> None:
    """The precondition rejects unknown lights."""
    with pytest.raises(deal.PreContractError):
        distances_from(SQUARE_WIRING, UNKNOWN)


def test_one_way_wiring_breaks_postcondition() -> None:
    """An asymmetric result is refused."""
    checked = deal.post(is_symmetric)(one_way)
    with pytest.raises(deal.PostContractError):
        checked("x")


def test_unwired_centre_breaks_postcondition() -> None:
    """A centre outside the wiring is refused."""
    checked = deal.ensure(centre_is_wired)(far_light)
    with pytest.raises(deal.PostContractError):
        checked(SQUARE_WIRING)
