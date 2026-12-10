"""Part 1: propagate which links are connected."""

from collections import deque
from collections.abc import Mapping

from days.day09.solution.constants import DAMAGED, OBSTRUCTION, SIDES_PER_SHAPE
from days.day09.solution.traces.board import Board
from days.day09.solution.traces.shapes import Shape, shape_with_sides
from lib.grid import Direction, Point

type Link = tuple[Point, Point]


def link_of(cell: Point, side: Direction) -> Link:
    """The canonical key of the boundary on `side` of `cell`."""
    other = side.step(cell)
    return min(cell, other), max(cell, other)


def links_around(cell: Point) -> dict[Direction, Link]:
    """The four links of `cell`, by side."""
    return {side: link_of(cell, side) for side in Direction.orthogonal()}


def _record(links: dict[Link, bool], link: Link, *, connected: bool) -> None:
    if links.setdefault(link, connected) != connected:
        raise ValueError(f"tiles disagree about link {link}")


def _start_cell(board: Board, links: dict[Link, bool], cell: Point) -> None:
    tile = board.tile(cell)
    for side, link in links_around(cell).items():
        if tile == OBSTRUCTION or not board.inside(side.step(cell)):
            _record(links, link, connected=False)
        if tile not in {OBSTRUCTION, DAMAGED}:
            _record(links, link, connected=side in Shape(tile).sides)


def starting_links(board: Board) -> dict[Link, bool]:
    """The links decided by edges, obstructions and given traces."""
    links: dict[Link, bool] = {}
    for cell in board.cells():
        _start_cell(board, links, cell)
    return links


def forced_links(links: Mapping[Link, bool], cell: Point) -> dict[Link, bool]:
    """The links of `cell` the two-sides rule decides; ValueError if no shape fits."""
    around = links_around(cell).values()
    connected = sum(links.get(link, False) for link in around)
    undecided_links = [link for link in around if link not in links]
    reachable = connected + len(undecided_links)
    if connected > SIDES_PER_SHAPE or reachable < SIDES_PER_SHAPE:
        raise ValueError(f"no shape fits damaged cell {cell}")
    if SIDES_PER_SHAPE not in {connected, reachable}:
        return {}
    return dict.fromkeys(undecided_links, connected != SIDES_PER_SHAPE)


def _settle(links: dict[Link, bool], cell: Point) -> list[Link]:
    forced = forced_links(links, cell)
    links.update(forced)
    return list(forced)


def _is_damaged(board: Board, cell: Point) -> bool:
    return board.inside(cell) and board.tile(cell) == DAMAGED


def propagate(board: Board) -> dict[Link, bool]:
    """Decide links until no damaged cell forces another one."""
    links = starting_links(board)
    pending = deque(cell for cell in board.cells() if _is_damaged(board, cell))
    while pending:
        for link in _settle(links, pending.popleft()):
            pending.extend(cell for cell in link if _is_damaged(board, cell))
    return links


def _decided_sides(links: dict[Link, bool], cell: Point) -> dict[Direction, bool]:
    around = links_around(cell)
    return {side: links[link] for side, link in around.items() if link in links}


def deduced_shapes(board: Board, links: dict[Link, bool]) -> dict[Point, Shape]:
    """The shape of every given trace and every deduced damaged cell."""
    shapes: dict[Point, Shape] = {}
    for cell in board.cells():
        tile = board.tile(cell)
        if tile == DAMAGED:
            decided = _decided_sides(links, cell)
            if len(decided) == len(Direction.orthogonal()):
                connected_sides = frozenset(side for side, connected in decided.items() if connected)
                shapes[cell] = shape_with_sides(connected_sides)
        elif tile != OBSTRUCTION:
            shapes[cell] = Shape(tile)
    return shapes
