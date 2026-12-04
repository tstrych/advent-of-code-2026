"""Focused regressions in lib/: whitespace collapsing, bfs with repeated neighbours."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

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
