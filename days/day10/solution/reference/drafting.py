"""Random crystals and region text shared by the random region generators."""

import random

from days.day10.solution import constants
from days.day10.solution.region import Cell


def random_paths(rng: random.Random, interior: list[Cell]) -> list[Cell]:
    """The interior cells that the random draw leaves free of crystals, in order."""
    return [cell for cell in interior if rng.randrange(constants.PERCENT) >= constants.CRYSTAL_PERCENT]


def _draft_row(cells: dict[Cell, str], row: int, width: int) -> str:
    cols = range(width)
    return "".join(cells.get((row, col), constants.CRYSTAL) for col in cols)


def draft_text(cells: dict[Cell, str], height: int, width: int) -> str:
    """Region text of the marked cells; every other cell is a crystal."""
    return "\n".join(_draft_row(cells, row, width) for row in range(height))
