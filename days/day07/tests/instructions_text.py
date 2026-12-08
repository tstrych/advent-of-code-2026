"""Literal instruction texts and a compact notation for positions and equations."""

from fractions import Fraction

from days.day07.solution.locations.instructions import Location, Position
from days.day07.solution.locations.system import Equation

EXAMPLE1 = (
    "A is at 10606,13707\n"
    "B is +17,-161 from A\n"
    "C is -91,+60 from D\n"
    "E is at 10379,13888\n"
    "G is +0,-0 from H\n"
    "SHOVEL is between F and C\n"
    "F is at 9960,13817\n"
    "D is between E and B\n"
)

GADGET = "C is at 10,20\nA is +4,-8 from X\nX is between A and C\nQ is +1,+1 from R\n"

THIRDS = "A is between X and C\nX is between A and D\nC is at 0,0\nD is at 3,6\n"

SHOVEL_ANSWER = "10185,13797"
BARREL_ANSWER = "14,12"


def position_at(pair: str) -> Position:
    """A position written as `x,y`."""
    x, y = pair.split(",")
    return Position(int(x), int(y))


def known_positions(**pairs: str) -> dict[Location, Position]:
    """Known positions, one `location="x,y"` keyword each."""
    return {location: position_at(pair) for location, pair in pairs.items()}


def equation(right_side: str, **coefficients: int) -> Equation:
    """An equation from its `x,y` right side and one `location=coefficient` keyword each."""
    x, y = right_side.split(",")
    exact = {location: Fraction(coefficient) for location, coefficient in coefficients.items()}
    return Equation(exact, (Fraction(x), Fraction(y)))


EXAMPLE1_KNOWN = frozendict(
    known_positions(
        A="10606,13707",
        B="10623,13546",
        C="10410,13777",
        D="10501,13717",
        E="10379,13888",
        F="9960,13817",
        SHOVEL=SHOVEL_ANSWER,
    )
)
