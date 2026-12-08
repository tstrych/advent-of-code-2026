"""All instructions at once as linear equations, eliminated exactly."""

from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
from typing import NamedTuple

import deal

from days.day07.solution import constants
from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Location,
    Midpoint,
    Offset,
    Position,
)

type Scaled = tuple[Fraction, Fraction]


class Equation(NamedTuple):
    """Sum of coefficient times position equals the right side, on both axes."""

    coefficients: dict[Location, Fraction]
    right_side: Scaled


def _equation(terms: Iterable[tuple[Location, int]], x: int, y: int) -> Equation:
    coefficients: dict[Location, Fraction] = {}
    for term_location, term_coefficient in terms:
        coefficients[term_location] = coefficients.get(term_location, Fraction()) + term_coefficient
    nonzero = {location: coefficient for location, coefficient in coefficients.items() if coefficient}
    return Equation(nonzero, (Fraction(x), Fraction(y)))


def equation_of(instruction: Instruction) -> Equation:
    """Read one instruction as a linear relation between positions."""
    match instruction:
        case Fixed(location=location, position=position):
            return _equation([(location, 1)], position.x, position.y)
        case Offset(location=location, anchor=anchor, step=step):
            return _equation([(location, 1), (anchor, -1)], step.x, step.y)
        case Midpoint(location=location, first=first, second=second):
            terms = [(location, constants.MIDPOINT_DIVISOR), (first, -1), (second, -1)]
            return _equation(terms, 0, 0)


def _minus_multiple(equation: Equation, factor: Fraction, pivot_equation: Equation) -> Equation:
    coefficients = dict(equation.coefficients)
    for location, coefficient in pivot_equation.coefficients.items():
        remaining = coefficients.get(location, Fraction()) - factor * coefficient
        if remaining:
            coefficients[location] = remaining
        else:
            coefficients.pop(location, None)
    x, y = equation.right_side
    pivot_x, pivot_y = pivot_equation.right_side
    return Equation(coefficients, (x - factor * pivot_x, y - factor * pivot_y))


def _normalised(equation: Equation, pivot: Location) -> Equation:
    divisor = equation.coefficients[pivot]
    coefficients = {location: coefficient / divisor for location, coefficient in equation.coefficients.items()}
    x, y = equation.right_side
    return Equation(coefficients, (x / divisor, y / divisor))


def reduce_equation(equation: Equation, pivots: Mapping[Location, Equation]) -> Equation:
    """Subtract pivot equations until no pivot location remains."""
    reduced = equation
    for location in equation.coefficients:
        if location in pivots and location in reduced.coefficients:
            factor = reduced.coefficients[location]
            reduced = _minus_multiple(reduced, factor, pivots[location])
    return reduced


def _reduced_by(equation: Equation, pivot: Location, normalised: Equation) -> Equation:
    if pivot not in equation.coefficients:
        return equation
    return _minus_multiple(equation, equation.coefficients[pivot], normalised)


def _with_pivot(pivots: Mapping[Location, Equation], reduced: Equation) -> dict[Location, Equation]:
    pivot = min(reduced.coefficients)
    normalised = _normalised(reduced, pivot)
    reduced_pivots = {location: _reduced_by(equation, pivot, normalised) for location, equation in pivots.items()}
    return {**reduced_pivots, pivot: normalised}


def _is_own_pivot(pivot: Location, equation: Equation, pivots: Mapping[Location, Equation]) -> bool:
    shared = pivots.keys() & equation.coefficients.keys()
    return shared == {pivot} and equation.coefficients[pivot] == 1


def is_reduced_echelon(pivots: dict[Location, Equation]) -> bool:
    """Tell whether each pivot has coefficient one and appears in no other pivot equation."""
    return all(_is_own_pivot(pivot, equation, pivots) for pivot, equation in pivots.items())


@deal.post(is_reduced_echelon)
def eliminate(equations: Iterable[Equation]) -> dict[Location, Equation]:
    """Gauss-Jordan elimination, returning the pivot equations."""
    pivots: dict[Location, Equation] = {}
    for equation in equations:
        reduced = reduce_equation(equation, pivots)
        if reduced.coefficients:
            pivots = _with_pivot(pivots, reduced)
        elif any(reduced.right_side):
            x, y = reduced.right_side
            raise ValueError(f"instructions contradict each other: 0 = {x},{y}")
    return pivots


def determined_position(instructions: Sequence[Instruction], target: Location) -> Position:
    """Position of a location that all instructions together fix."""
    pivots = eliminate(map(equation_of, instructions))
    if target not in pivots or set(pivots[target].coefficients) != {target}:
        raise LookupError(f"{target} is not determined by {len(instructions)} instructions")
    x, y = pivots[target].right_side
    if not (x.is_integer() and y.is_integer()):
        raise ValueError(f"position of {target} is not integral: {x},{y}")
    return Position(int(x), int(y))
