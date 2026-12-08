"""The deal contracts on locate_all and eliminate."""

from collections.abc import Mapping, Sequence

import deal
import pytest

from days.day07.solution import solve
from days.day07.solution.locations.instructions import Instruction, Location, Position, parse_instructions
from days.day07.solution.locations.locating import known_are_named, locate_all
from days.day07.solution.locations.system import Equation, eliminate, equation_of, is_reduced_echelon
from days.day07.tests.instructions_text import (
    BARREL_ANSWER,
    EXAMPLE1,
    EXAMPLE1_KNOWN,
    GADGET,
    SHOVEL_ANSWER,
    equation,
    known_positions,
)

pytestmark = pytest.mark.contract

LOCATIONS_PACKAGE = "days.day07.solution.locations"
UNSCALED = frozendict({"A": equation("0,0", A=2)})
MIXED = equation("0,0", A=1, B=1)
UNREDUCED = frozendict({"A": MIXED, "B": equation("0,0", B=1)})


def _rejects_example(instructions: Sequence[Instruction], known: Mapping[Location, Position]) -> bool:
    return (instructions, known) != (parse_instructions(EXAMPLE1), dict(EXAMPLE1_KNOWN))


def _left_unscaled(unscaled: Equation, _pivot: Location) -> Equation:
    return unscaled


def test_parts_run_under_contracts() -> None:
    """Real inputs satisfy both contracts."""
    assert solve.part1(solve.parse(EXAMPLE1)) == SHOVEL_ANSWER
    assert solve.part2(solve.parse(GADGET)) == BARREL_ANSWER


def test_known_are_named() -> None:
    """The predicate rejects names without an instruction."""
    assert known_are_named(parse_instructions(EXAMPLE1), EXAMPLE1_KNOWN)
    assert not known_are_named((), known_positions(GHOST="0,0"))


def test_is_reduced_echelon_accepts_elimination() -> None:
    """Eliminated pivots are in reduced echelon form."""
    pivots = eliminate(map(equation_of, parse_instructions(GADGET)))
    assert is_reduced_echelon(pivots)


@pytest.mark.parametrize("pivots", [UNSCALED, UNREDUCED])
def test_is_reduced_echelon_rejects(pivots: Mapping[Location, Equation]) -> None:
    """Unscaled or unreduced pivots are rejected."""
    assert not is_reduced_echelon(dict(pivots))


def test_ensure_violation(monkeypatch: pytest.MonkeyPatch) -> None:
    """locate_all hands its instructions and known positions to the ensure and fails when rejected."""
    monkeypatch.setattr(f"{LOCATIONS_PACKAGE}.locating.known_are_named", _rejects_example)
    with pytest.raises(deal.PostContractError):
        locate_all(parse_instructions(EXAMPLE1))


def test_post_violation(monkeypatch: pytest.MonkeyPatch) -> None:
    """An elimination that never normalises breaks the post condition of eliminate."""
    monkeypatch.setattr(f"{LOCATIONS_PACKAGE}.system._normalised", _left_unscaled)
    with pytest.raises(deal.PostContractError):
        eliminate([equation("0,0", A=2)])
