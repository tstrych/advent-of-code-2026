"""Parsing the optional block naming the anchor and query lights."""

from dataclasses import dataclass

from days.day06.solution.constants import (
    ANCHOR_COUNT,
    ANCHOR_SEPARATOR,
    DEFAULT_ANCHORS,
    DEFAULT_QUERY,
    LIST_SEPARATOR,
    QUERY_MARK,
)
from days.day06.solution.panel.wiring import Light, Wiring
from lib.parsing import lines

type Point = tuple[int, int]
type Anchor = tuple[Light, Point]


@dataclass(frozen=True)
class Placement:
    """Lights with known coordinates and the light being asked about."""

    anchors: tuple[Anchor, ...]
    query: Light


@dataclass(frozen=True)
class Manual:
    """The wiring together with what to place in it."""

    wiring: Wiring
    placement: Placement


def default_placement() -> Placement:
    """The anchors and query of the real puzzle."""
    return Placement(anchors=DEFAULT_ANCHORS, query=DEFAULT_QUERY)


def split_mark(line: str) -> tuple[Light, str]:
    """Split `ID@mark` into the light and its mark."""
    light, separator, mark = line.partition(ANCHOR_SEPARATOR)
    if not separator:
        raise ValueError(f"malformed line {line!r}, expected 'ID@x,y' or 'ID@?'")
    return int(light), mark


def parse_point(text: str) -> Point:
    """Read `x,y`."""
    x_text, y_text = text.split(LIST_SEPARATOR)
    return int(x_text), int(y_text)


def format_point(point: Point) -> str:
    """The point as `x,y`."""
    return LIST_SEPARATOR.join(str(coordinate) for coordinate in point)


def parse_placement(block: str) -> Placement:
    """Read the anchor lines and the single query line."""
    marks = [split_mark(line) for line in lines(block)]
    queries = [light for light, mark in marks if mark == QUERY_MARK]
    known = [(light, mark) for light, mark in marks if mark != QUERY_MARK]
    anchors = tuple((light, parse_point(mark)) for light, mark in known)
    if len(queries) != 1 or len(anchors) != ANCHOR_COUNT:
        raise ValueError(f"bad block {block!r}, expected {ANCHOR_COUNT} anchors and 1 query")
    return Placement(anchors=anchors, query=queries[0])
