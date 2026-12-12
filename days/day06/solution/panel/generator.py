"""Random scrambled grid manuals for differential testing."""

import random
from collections import defaultdict

from days.day06.solution.constants import (
    ANCHOR_SEPARATOR,
    GRID_SIDES,
    LABEL_SPREAD,
    LINE_SEPARATOR,
    LIST_SEPARATOR,
    MAX_SHIFT,
    QUERY_MARK,
)
from days.day06.solution.panel.orientation import Cell, Move, orientations
from days.day06.solution.panel.placement import default_placement, format_point
from days.day06.solution.panel.wiring import Light

type Wire = tuple[Light, Light]


def grid_wires(labels: list[Light], side: int) -> list[Wire]:
    """Every orthogonal wire of a `side` x `side` grid laid out row by row."""
    wires: list[Wire] = []
    for index, here in enumerate(labels):
        if index % side + 1 < side:
            wires.append((here, labels[index + 1]))
        if index + side < len(labels):
            wires.append((here, labels[index + side]))
    return wires


def group_by_head(rng: random.Random, wires: list[Wire]) -> dict[Light, list[Light]]:
    """Randomly orient each wire and collect the targets under their head."""
    targets_by_head: defaultdict[Light, list[Light]] = defaultdict(list)
    for wire in wires:
        head, target = rng.sample(wire, 2)
        targets_by_head[head].append(target)
    return dict(targets_by_head)


def format_line(head: Light, targets: list[Light]) -> str:
    """One manual line `head-t1,t2,...`."""
    listed = LIST_SEPARATOR.join(str(target) for target in targets)
    return LINE_SEPARATOR.join((str(head), listed))


def wiring_lines(rng: random.Random, labels: list[Light], side: int) -> list[str]:
    """Scrambled manual lines for the grid."""
    targets_by_head = group_by_head(rng, grid_wires(labels, side))
    heads = list(targets_by_head)
    rng.shuffle(heads)
    for targets in targets_by_head.values():
        rng.shuffle(targets)
    return [format_line(head, targets_by_head[head]) for head in heads]


def offset_from(origin: Cell, cell: Cell) -> Cell:
    """The vector leading from `origin` to `cell`."""
    return cell[0] - origin[0], cell[1] - origin[1]


def collinear(first: Cell, second: Cell, third: Cell) -> bool:
    """Whether the three cells lie on one straight line."""
    down, right = offset_from(first, second)
    other_down, other_right = offset_from(first, third)
    return down * other_right == right * other_down


def anchor_cells(labels: list[Light], side: int) -> list[Cell]:
    """Row-major cells of the anchor lights."""
    return [divmod(labels.index(light), side) for light, _ in default_placement().anchors]


def random_labels(rng: random.Random, side: int) -> list[Light]:
    """Row-major labels in which the anchor lights are not collinear."""
    placement = default_placement()
    required = [light for light, _ in placement.anchors]
    required.append(placement.query)
    area = side * side
    others = [light for light in range(1, LABEL_SPREAD * area) if light not in required]
    labels = required + rng.sample(others, area - len(required))
    rng.shuffle(labels)
    while collinear(*anchor_cells(labels, side)):
        rng.shuffle(labels)
    return labels


def mark_line(light: Light, mark: str) -> str:
    """One line `ID@mark`."""
    return ANCHOR_SEPARATOR.join((str(light), mark))


def random_move(rng: random.Random) -> Move:
    """A random orientation and translation."""
    across = rng.randint(-MAX_SHIFT, MAX_SHIFT)
    along = rng.randint(-MAX_SHIFT, MAX_SHIFT)
    return Move(orientation=rng.choice(orientations()), shift=(across, along))


def anchor_lines(rng: random.Random, labels: list[Light], side: int) -> list[str]:
    """Anchor and query lines for a randomly oriented and shifted grid."""
    move = random_move(rng)
    cells = anchor_cells(labels, side)
    placement = default_placement()
    mark_lines = [
        mark_line(light, format_point(move.apply(cell)))
        for (light, _), cell in zip(placement.anchors, cells, strict=True)
    ]
    mark_lines.append(mark_line(placement.query, QUERY_MARK))
    return mark_lines


def random_manual(rng: random.Random) -> str:
    """A random small scrambled grid manual with its anchors."""
    side = rng.choice(GRID_SIDES)
    labels = random_labels(rng, side)
    wire_lines = wiring_lines(rng, labels, side)
    return "\n".join([*wire_lines, "", *anchor_lines(rng, labels, side), ""])
