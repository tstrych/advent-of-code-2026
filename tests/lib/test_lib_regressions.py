"""Focused tests in lib/: whitespace, element stripping, bfs with repeated neighbours, grid shape, points."""

from __future__ import annotations

import pytest
from pydantic import Field

from lib.grid import EmptyGridError, ParsedGrid, grid, grid_cells, moved, negated, offset_between
from lib.parsing import collapsed, strip_elements
from lib.records import MutableRecord
from lib.search import bfs


@pytest.mark.unit
def test_runs_of_whitespace_become_one_space() -> None:
    """Newlines, tabs and repeated spaces inside the text collapse; the ends are trimmed."""
    assert collapsed("  one\n\ttwo   three \n") == "one two three"


@pytest.mark.unit
def test_whitespace_only_collapses_to_nothing() -> None:
    """A text of only whitespace has no words left."""
    assert not collapsed(" \n\t ")


class TwiceListed(MutableRecord):
    """`a` lists `b` twice; every expansion is recorded."""

    expanded: list[str] = Field(default_factory=list)

    def neighbours(self, state: str) -> list[str]:
        """Record the expansion; `a` -> [b, b], anything else -> []."""
        self.expanded.append(state)
        return ["b", "b"] if state == "a" else []


@pytest.mark.regression
def test_bfs_queues_a_repeated_neighbour_once() -> None:
    """A neighbour listed twice by the same state is reached once and expanded once."""
    graph = TwiceListed()
    assert bfs("a", graph.neighbours) == {"a": 0, "b": 1}
    assert graph.expanded == ["a", "b"]


@pytest.mark.unit
def test_grid_names_its_parts() -> None:
    """grid() returns cells, height and width by name (and still unpacks as a triple)."""
    cells = {(0, 0): "a", (0, 1): "b", (1, 0): "c"}
    assert grid("ab\nc\n") == ParsedGrid(cells, height=2, width=2)


@pytest.mark.unit
@pytest.mark.parametrize("text", ["", "\n\n"])
def test_empty_text_is_no_grid(text: str) -> None:
    """grid() raises EmptyGridError naming text without a row; grid_cells() finds no cells in it."""
    with pytest.raises(EmptyGridError, match="at least one row"):
        grid(text)
    assert not grid_cells(text)


@pytest.mark.unit
@pytest.mark.parametrize(("text", "cell"), [(" \n", " "), ("X", "X")])
def test_one_row_of_spaces_or_letters_is_a_grid(text: str, cell: str) -> None:
    """Only newlines make a text empty: a row of one space, or of one X, is a 1x1 grid."""
    assert grid(text) == ParsedGrid({(0, 0): cell}, height=1, width=1)


@pytest.mark.unit
def test_strip_elements_leaves_nothing_by_default() -> None:
    """Without a replacement the element vanishes and its neighbours close up."""
    assert strip_elements("a<x>b</x>c", "x") == "ac"


@pytest.mark.unit
def test_point_arithmetic() -> None:
    """moved, offset_between and negated agree with each other."""
    start, end = (2, 5), (4, 1)
    offset = offset_between(start, end)
    assert moved(start, offset) == end
    assert moved(end, negated(offset)) == start
