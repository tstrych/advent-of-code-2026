"""Unit cases for the linear system."""

from collections.abc import Mapping

import pytest

from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Location,
    Midpoint,
    Offset,
    parse_instructions,
)
from days.day07.solution.locations.system import (
    Equation,
    determined_position,
    eliminate,
    equation_of,
    reduce_equation,
)
from days.day07.tests.instructions_text import EXAMPLE1, GADGET, SHOVEL_ANSWER, equation, position_at

pytestmark = pytest.mark.unit

STEP_EQUATION = equation("17,-161", B=1, A=-1)
ANCHOR = "A"
STEP_OFFSET = Offset(location="B", anchor=ANCHOR, step=position_at("17,-161"))
MIDPOINT_EQUATION = equation(
    "0,0",
    Z=2,
    P=-1,
    Q=-1,
)


@pytest.mark.parametrize(
    ("instruction", "expected"),
    [
        (Fixed(location="A", position=position_at("3,-4")), equation("3,-4", A=1)),
        (STEP_OFFSET, STEP_EQUATION),
        (Midpoint(location="Z", first="P", second="Q"), MIDPOINT_EQUATION),
        (
            Midpoint(location="Z", first="P", second="P"),
            equation("0,0", Z=2, P=-2),
        ),
        (
            Midpoint(location="Z", first="Z", second="Q"),
            equation("0,0", Z=1, Q=-1),
        ),
        (Offset(location="Y", anchor="Y", step=position_at("1,1")), equation("1,1")),
    ],
)
def test_equation_of(instruction: Instruction, expected: Equation) -> None:
    """Instructions become relations with zero coefficients dropped."""
    assert equation_of(instruction) == expected


@pytest.mark.parametrize(
    ("reducible", "pivots", "expected"),
    [
        (STEP_EQUATION, {ANCHOR: equation("10606,13707", A=1)}, equation("10623,13546", B=1)),
        (STEP_EQUATION, {}, STEP_EQUATION),
        (
            equation("3,3", A=1, B=1),
            {"A": equation("1,1", A=1, B=1), "B": equation("5,5", B=1)},
            equation("2,2"),
        ),
    ],
)
def test_reduce_equation(reducible: Equation, pivots: Mapping[Location, Equation], expected: Equation) -> None:
    """Pivot locations are subtracted out."""
    assert reduce_equation(reducible, pivots) == expected


def test_eliminate_gadget() -> None:
    """The gadget fixes the barrel and leaves the noise undetermined."""
    assert eliminate(map(equation_of, parse_instructions(GADGET))) == {
        "X": equation("14,12", X=1),
        "A": equation("18,4", A=1),
        "C": equation("10,20", C=1),
        "Q": equation("1,1", Q=1, R=-1),
    }


def test_eliminate_redundant_equation() -> None:
    """A repeated equation reduces away silently."""
    pivots = eliminate(map(equation_of, parse_instructions("A is at 1,2\nA is at 1,2")))
    assert pivots == {"A": equation("1,2", A=1)}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("A is at 1,2\nA is at 1,3", "instructions contradict each other: 0 = 0,1"),
        ("Y is +1,+1 from Y", "0 = 1,1"),
    ],
)
def test_eliminate_contradiction(text: str, message: str) -> None:
    """Contradicting instructions raise."""
    equations = tuple(map(equation_of, parse_instructions(text)))
    with pytest.raises(ValueError, match=message):
        eliminate(equations)


def test_determined_position_example() -> None:
    """The system agrees with part 1."""
    located = determined_position(parse_instructions(EXAMPLE1), "SHOVEL")
    assert located == position_at(SHOVEL_ANSWER)


@pytest.mark.parametrize(
    ("text", "target", "message"),
    [
        (EXAMPLE1, "G", "G is not determined by 8 instructions"),
        (GADGET, "R", "R is not determined by 4 instructions"),
    ],
)
def test_determined_position_undetermined(text: str, target: str, message: str) -> None:
    """Undetermined locations raise LookupError."""
    puzzle = parse_instructions(text)
    with pytest.raises(LookupError, match=message):
        determined_position(puzzle, target)


@pytest.mark.parametrize(
    ("end", "message"),
    [
        ("1,1", "position of Z is not integral: 1/2,1/2"),
        ("2,1", "not integral: 1,1/2"),
    ],
)
def test_determined_position_not_integral(end: str, message: str) -> None:
    """A fractional position raises."""
    puzzle = parse_instructions(f"A is at 0,0\nB is at {end}\nZ is between A and B")
    with pytest.raises(ValueError, match=message):
        determined_position(puzzle, "Z")
