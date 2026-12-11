"""Min-cost matching of robots to shelters by BFS distance."""

import math

import numpy as np
from scipy.optimize import linear_sum_assignment

from days.day10.solution.region import Cell, Region, distances_from


class NoMatchingError(ValueError):
    """No one-to-one choice of reachable shelters exists for the robots."""


def _robot_row(region: Region, robot: Cell) -> list[float]:
    reached = distances_from(region.walkable, robot)
    return [float(reached[shelter]) if shelter in reached else math.inf for shelter in region.shelters]


def region_cost(region: Region) -> int:
    """Fewest total moves to put every robot of the region on its own shelter."""
    if len(region.robots) != len(region.shelters):
        counts = f"{len(region.robots)} robots and {len(region.shelters)} shelters"
        message = f"expected as many shelters as robots, got {counts}"
        raise NoMatchingError(message)
    matrix = np.array([_robot_row(region, robot) for robot in region.robots], dtype=np.float64)
    try:
        rows, cols = linear_sum_assignment(matrix)
    except ValueError as error:
        message = f"no matching of robots {region.robots} to reachable shelters {region.shelters}"
        raise NoMatchingError(message) from error
    return int(matrix[rows, cols].sum())
