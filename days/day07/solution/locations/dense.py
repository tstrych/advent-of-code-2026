"""Dense floating-point least-squares reference."""

from collections.abc import Mapping, Sequence

import numpy as np
from numpy.typing import NDArray

from days.day07.solution import constants
from days.day07.solution.locations.instructions import (
    Fixed,
    Instruction,
    Location,
    Midpoint,
    Offset,
    Position,
    dependencies_of,
)

type Matrix = NDArray[np.float64]
type Coefficients = NDArray[np.float64]
type RightSide = tuple[int, int]


def _dense_equation(instruction: Instruction, columns: Mapping[Location, int]) -> tuple[Coefficients, RightSide]:
    coefficients = np.zeros(len(columns))
    match instruction:
        case Fixed(location=location, position=position):
            coefficients[columns[location]] += 1
            return coefficients, (position.x, position.y)
        case Offset(location=location, anchor=anchor, step=step):
            coefficients[columns[location]] += 1
            coefficients[columns[anchor]] -= 1
            return coefficients, (step.x, step.y)
        case Midpoint(location=location, first=first, second=second):
            coefficients[columns[location]] += constants.MIDPOINT_DIVISOR
            coefficients[columns[first]] -= 1
            coefficients[columns[second]] -= 1
            return coefficients, (0, 0)


def _system(instructions: Sequence[Instruction], columns: Mapping[Location, int]) -> tuple[Matrix, Matrix]:
    matrix = np.zeros((len(instructions), len(columns)))
    right_sides = np.zeros((len(instructions), len(Position._fields)))
    for index, instruction in enumerate(instructions):
        coefficients, right_side = _dense_equation(instruction, columns)
        matrix[index] = coefficients
        right_sides[index] = right_side
    return matrix, right_sides


def _columns(instructions: Sequence[Instruction]) -> Mapping[Location, int]:
    locations = sorted(
        {location for instruction in instructions for location in (instruction.location, *dependencies_of(instruction))}
    )
    return {location: column for column, location in enumerate(locations)}


def _is_determined(matrix: Matrix, column: int) -> bool:
    unit = np.zeros(matrix.shape[1])
    unit[column] = 1
    extended = np.vstack([matrix, unit])
    return bool(np.linalg.matrix_rank(extended) == np.linalg.matrix_rank(matrix))


def locate_by_least_squares(instructions: Sequence[Instruction], target: Location) -> Position:
    """Position of a determined location by numpy least squares."""
    columns = _columns(instructions)
    matrix, right_sides = _system(instructions, columns)
    if not _is_determined(matrix, columns[target]):
        raise LookupError(f"{target} is not determined by {len(instructions)} instructions")
    positions = np.linalg.lstsq(matrix, right_sides, rcond=None)[0]
    if not np.allclose(matrix @ positions, right_sides):
        raise ValueError(f"instructions contradict each other when locating {target}")
    x, y = positions[columns[target]]
    return Position(round(float(x)), round(float(y)))
