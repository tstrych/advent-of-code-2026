"""Focused tests in lib/: whitespace collapsing, bfs with repeated neighbours, grid shape and point arithmetic."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from lib.grid import EmptyGridError, ParsedGrid, grid, grid_cells, moved, negated, offset_between
from lib.parsing import collapsed
from lib.search import bfs


@pytest.mark.unit
def test_runs_of_whitespace_become_one_space() -> None:
    """Newlines, tabs and repeated spaces inside the text collapse; the ends are trimmed."""
    assert collapsed("  one\n\ttwo   three \n") == "one two three"


@pytest.mark.unit
def test_whitespace_only_collapses_to_nothing() -> None:
    """A text of only whitespace has no words left."""
    assert not collapsed(" \n\t ")


@dataclass
class TwiceListed:
    """`a` lists `b` twice; every expansion is recorded."""

    expanded: list[str] = field(default_factory=list)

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
def test_point_arithmetic() -> None:
    """moved, offset_between and negated agree with each other."""
    start, end = (2, 5), (4, 1)
    offset = offset_between(start, end)
    assert moved(start, offset) == end
    assert moved(end, negated(offset)) == start
