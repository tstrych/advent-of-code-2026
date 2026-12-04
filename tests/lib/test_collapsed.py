"""lib.parsing.collapsed: every whitespace run becomes one space."""

from __future__ import annotations

import pytest

from lib.parsing import collapsed


@pytest.mark.unit
def test_runs_of_whitespace_become_one_space() -> None:
    """Newlines, tabs and repeated spaces inside the text collapse; the ends are trimmed."""
    assert collapsed("  one\n\ttwo   three \n") == "one two three"


@pytest.mark.unit
def test_whitespace_only_collapses_to_nothing() -> None:
    """A text of only whitespace has no words left."""
    assert not collapsed(" \n\t ")
