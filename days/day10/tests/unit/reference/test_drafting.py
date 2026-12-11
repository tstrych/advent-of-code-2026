"""Tests for drafting random region text."""

import random

import pytest

from days.day10.solution.reference.drafting import draft_text, random_paths

pytestmark = pytest.mark.unit


def test_draft_text_fills_gaps_with_crystals() -> None:
    """Cells without a mark become crystals."""
    assert draft_text({(0, 1): "@", (1, 0): "S"}, 2, 3) == "#@#\nS##"


def test_random_paths_keeps_interior_order() -> None:
    """The paths are a repeatable ordered selection of the interior."""
    interior = [(row, col) for row in range(4) for col in range(5)]
    paths = random_paths(random.Random(3), interior)
    assert paths == sorted(set(paths) & set(interior))
    assert 0 < len(paths) < len(interior)
    assert paths == random_paths(random.Random(3), interior)
