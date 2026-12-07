"""Literal grids shared by the day 06 tests."""

from days.day06.solution.panel.orientation import Orientation

SQUARE = "5-2,4,6,8\n1-2,4\n3-2,6\n7-4,8\n9-6,8\n"
SIDE = 3
LIGHTS = tuple(range(1, SIDE * SIDE + 1))
CENTRE = 5
CORNERS = (1, 3, 7, 9)
UNKNOWN = 42
REAL_QUERY = 2026
NEIGHBOURS = (
    (2, 4),
    (1, 3, 5),
    (2, 6),
    (1, 5, 7),
    (2, 4, 6, 8),
    (3, 5, 9),
    (4, 8),
    (5, 7, 9),
    (6, 8),
)
SQUARE_WIRING = frozendict(
    {light: frozenset(linked) for light, linked in zip(LIGHTS, NEIGHBOURS, strict=True)},
)
SQUARE_CELLS = frozendict({light: divmod(light - 1, SIDE) for light in LIGHTS})
PATH = "1-2\n2-3\n"
RING = "1-2,3\n4-2,3\n"
IDENTITY = Orientation(swap=False, sign_x=1, sign_y=1)
