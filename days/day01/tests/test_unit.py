"""Unit tests for day 01 helpers."""

import pytest

from days.day01.solution import solve

pytestmark = pytest.mark.unit

PICKED = 3


def test_parse_ranks_by_frequency() -> None:
    """Duplicates are counted once; the most frequent ID comes first."""
    assert solve.parse("55\n57\n57\n") == (57, 55)


def test_parse_without_trailing_newline() -> None:
    """The final newline is optional; equal counts keep their order."""
    assert solve.parse("1\n2\n3") == (1, 2, 3)


def test_parse_ignores_trailing_blank_lines() -> None:
    """Extra trailing blank lines are dropped."""
    assert solve.parse("1\n2\n\n") == (1, 2)


def test_parse_rejects_non_integer() -> None:
    """A non-integer line raises ValueError."""
    with pytest.raises(ValueError, match="ab"):
        solve.parse("12\nab\n")


def test_rank_by_frequency_orders_by_count() -> None:
    """IDs come most frequent first."""
    assert solve.rank_by_frequency((10, 20, 30, 20, 30, 20)) == (20, 30, 10)


def test_rank_by_frequency_keeps_every_id() -> None:
    """All distinct IDs are ranked, not only the picked ones."""
    ids = (1, 1, 1, 1, 2, 2, 2, 3, 3, 4)
    assert solve.rank_by_frequency(ids) == (1, 2, 3, 4)


def test_rank_by_frequency_empty() -> None:
    """No IDs give an empty ranking."""
    assert not solve.rank_by_frequency(())


def test_require_distinct_rejects_too_few() -> None:
    """Too few distinct IDs raise with the distinct count."""
    with pytest.raises(ValueError, match="2 distinct"):
        solve.require_distinct((8, 7), PICKED)


def test_require_distinct_allows_exact_count() -> None:
    """Exactly pick_count distinct IDs is accepted and returned unchanged."""
    assert solve.require_distinct((3, 2, 1), PICKED) == (3, 2, 1)


def test_require_distinct_honours_pick_count() -> None:
    """The pick_count argument is not hard-coded."""
    assert solve.require_distinct((5,), 1) == (5,)
