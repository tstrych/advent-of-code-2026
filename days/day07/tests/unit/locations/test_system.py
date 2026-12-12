"""Tests for the linear system of equations."""

from fractions import Fraction

import pytest

from days.day07.solution.locations.instructions import (
    Fixed,
    Midpoint,
    Offset,
    Position,
    format_position,
    parse_instructions,
)
from days.day07.solution.locations.system import (
    Equation,
    determined_position,
    eliminate,
    equation_of,
    reduce_equation,
)
from days.day07.tests.instructions_text import BARREL_ANSWER, GADGET

pytestmark = pytest.mark.unit

LOCATION_A = "A"
LOCATION_B = "B"
ONE = Fraction(1)

CHAIN = """SHOVEL is +1,+2 from B
B is between C and D
C is at 2,4
D is at 4,8
G is +0,-0 from H"""


def _equation(coefficients: dict[str, Fraction], x: int, y: int) -> Equation:
    return Equation(coefficients, (Fraction(x), Fraction(y)))


def _is_determined(location: str, pivot_equation: Equation) -> bool:
    return set(pivot_equation.coefficients) == {location}


def test_equation_of_fixed() -> None:
    """A fixed instruction is one location equal to its position."""
    equation = equation_of(Fixed(location=LOCATION_A, position=Position(3, 4)))
    assert equation == _equation({LOCATION_A: ONE}, 3, 4)


def test_equation_of_offset() -> None:
    """An offset is a difference equal to the step."""
    equation = equation_of(Offset(location=LOCATION_A, anchor=LOCATION_B, step=Position(1, -2)))
    expected = {LOCATION_A: ONE, LOCATION_B: -ONE}
    assert equation == _equation(expected, 1, -2)


def test_equation_of_repeated_location() -> None:
    """Repeated names accumulate and zeros are dropped."""
    equation = equation_of(Midpoint(location=LOCATION_A, first=LOCATION_A, second=LOCATION_B))
    expected = {LOCATION_A: ONE, LOCATION_B: -ONE}
    assert equation == _equation(expected, 0, 0)


def test_reduce_equation_removes_pivots() -> None:
    """Pivot locations are substituted away."""
    pivots = {LOCATION_A: _equation({LOCATION_A: ONE}, 3, 4)}
    equation = equation_of(Offset(location=LOCATION_B, anchor=LOCATION_A, step=Position(1, 1)))
    reduced = reduce_equation(equation, pivots)
    assert reduced == _equation({LOCATION_B: ONE}, 4, 5)


def test_eliminate_leaves_noise_undetermined() -> None:
    """X, A and C are determined, Q and R are not."""
    pivots = eliminate(map(equation_of, parse_instructions(GADGET)))
    determined = {location for location in pivots if _is_determined(location, pivots[location])}
    assert determined == {"X", LOCATION_A, "C"}


def test_eliminate_rejects_contradiction() -> None:
    """Two different fixed positions cannot both hold."""
    equations = map(equation_of, parse_instructions("A is at 1,1\nA is at 2,2"))
    with pytest.raises(ValueError, match="contradict"):
        eliminate(equations)


def test_determined_position_of_gadget() -> None:
    """The barrel is fixed by the instructions together."""
    position = determined_position(parse_instructions(GADGET), "X")
    assert format_position(position) == BARREL_ANSWER


def test_determined_position_follows_chain() -> None:
    """A forward chain gives the same position."""
    assert determined_position(parse_instructions(CHAIN), "SHOVEL") == Position(4, 8)


def test_determined_position_rejects_undetermined() -> None:
    """A location nothing fixes is an error."""
    with pytest.raises(LookupError, match="G is not determined"):
        determined_position(parse_instructions(CHAIN), "G")


def test_determined_position_rejects_fraction() -> None:
    """A non-integral position is an error."""
    text = "A is at 0,0\nB is at 1,1\nZ is between A and B"
    with pytest.raises(ValueError, match="1/2"):
        determined_position(parse_instructions(text), "Z")
