"""Grid coordinates of the lights and their fit onto the anchors."""

from collections.abc import Mapping
from itertools import product

from days.day06.solution.panel.distances import distances_from, find_corners
from days.day06.solution.panel.placement import Anchor, Placement, Point
from days.day06.solution.panel.wiring import Light, Wiring
from lib.records import Record

type Cell = tuple[int, int]
type Layout = Mapping[Light, Cell]


class Orientation(Record):
    """One of the rotations and flips of the grid."""

    swap: bool
    sign_x: int
    sign_y: int

    def apply(self, cell: Cell) -> Point:
        """Turn a (row, col) cell into a point."""
        row, col = cell
        first, second = (col, row) if self.swap else (row, col)
        return self.sign_x * first, self.sign_y * second


class Move(Record):
    """An orientation followed by a translation."""

    orientation: Orientation
    shift: Point

    def apply(self, cell: Cell) -> Point:
        """Where the cell ends up."""
        x, y = self.orientation.apply(cell)
        return x + self.shift[0], y + self.shift[1]


def orientations() -> tuple[Orientation, ...]:
    """All eight rotations and flips."""
    signs = (1, -1)
    choices = product((False, True), signs, signs)
    return tuple(
        Orientation(
            swap=swap,
            sign_x=sign_x,
            sign_y=sign_y,
        )
        for swap, sign_x, sign_y in choices
    )


def cell_between(near: int, far: int, side_span: int) -> Cell:
    """The (row, col) at distance `near` from (0, 0) and `far` from (0, `side_span`)."""
    row = (near + far - side_span) // 2
    return row, near - row


def layout_from(wiring: Wiring, origin: Light, neighbour_corner: Light) -> Layout:
    """Cells with `origin` at (0, 0) and `neighbour_corner` at the end of the first row."""
    from_origin = distances_from(wiring, origin)
    from_neighbour = distances_from(wiring, neighbour_corner)
    side_span = from_origin[neighbour_corner]
    return {light: cell_between(near, from_neighbour[light], side_span) for light, near in from_origin.items()}


def neighbour_corners(wiring: Wiring, origin: Light) -> tuple[Light, ...]:
    """The corners one grid side away from `origin`, sorted."""
    from_origin = distances_from(wiring, origin)
    side_span = max(from_origin.values()) // 2
    return tuple(corner for corner in find_corners(wiring) if from_origin[corner] == side_span)


def grid_layout(wiring: Wiring) -> Layout:
    """One consistent assignment of (row, col) cells to all lights."""
    origin = find_corners(wiring)[0]
    return layout_from(wiring, origin, min(neighbour_corners(wiring, origin)))


def cell_of(layout: Layout, light: Light) -> Cell:
    """The cell of `light`, which must be part of the grid."""
    if light not in layout:
        raise ValueError(f"light {light} not in the grid")
    return layout[light]


def move_onto(layout: Layout, anchor: Anchor, orientation: Orientation) -> Move:
    """The oriented move that puts the anchor light on its target."""
    light, (target_x, target_y) = anchor
    base_x, base_y = orientation.apply(cell_of(layout, light))
    shift = (target_x - base_x, target_y - base_y)
    return Move(orientation=orientation, shift=shift)


def shifted_query(layout: Layout, placement: Placement, orientation: Orientation) -> tuple[Point, ...]:
    """The query point if this orientation fits every anchor, otherwise nothing."""
    move = move_onto(layout, placement.anchors[0], orientation)
    for light, target in placement.anchors:
        if move.apply(cell_of(layout, light)) != target:
            return ()
    return (move.apply(cell_of(layout, placement.query)),)


def place(layout: Layout, placement: Placement) -> Point:
    """Coordinates of the query light under the only orientation matching the anchors."""
    query_points: list[Point] = []
    for orientation in orientations():
        query_points.extend(shifted_query(layout, placement, orientation))
    if len(query_points) != 1:
        raise ValueError(f"{len(query_points)} orientations fit anchors {placement.anchors}, expected 1")
    return query_points[0]
