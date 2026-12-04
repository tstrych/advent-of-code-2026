"""Unit tests for day 01 helpers."""

from collections import Counter

import pytest

from days.day01.solution import solve

pytestmark = pytest.mark.unit

PICKED = 3


def test_parse_keeps_order_and_duplicates() -> None:
    """Order is preserved and duplicates are kept."""
    assert solve.parse("57\n57\n55\n") == (57, 57, 55)


def test_parse_without_trailing_newline() -> None:
    """The final newline is optional."""
    assert solve.parse("1\n2\n3") == (1, 2, 3)


def test_parse_ignores_trailing_blank_lines() -> None:
    """Extra trailing blank lines are dropped."""
    assert solve.parse("1\n2\n\n") == (1, 2)


def test_parse_rejects_non_integer() -> None:
    """A non-integer line raises ValueError."""
    with pytest.raises(ValueError, match="ab"):
        solve.parse("12\nab\n")


def test_ranked_ids_requires_enough_distinct() -> None:
    """Too few distinct IDs raise with the distinct count."""
    counts = Counter({7: 1, 8: 2})
    with pytest.raises(ValueError, match="2 distinct"):
        solve.ranked_ids(counts, PICKED)


def test_count_ids_counts_occurrences() -> None:
    """Each ID is counted."""
    assert solve.count_ids((4, 4, 9)) == Counter({4: 2, 9: 1})


def test_count_ids_empty() -> None:
    """No IDs give an empty counter."""
    assert solve.count_ids(()) == Counter()


def test_ranked_ids_orders_by_count() -> None:
    """IDs come most frequent first."""
    counts = Counter({10: 1, 20: 3, 30: 2})
    assert solve.ranked_ids(counts, PICKED) == (20, 30, 10)


def test_ranked_ids_returns_all_ids() -> None:
    """All IDs are returned, not only the picked ones."""
    counts = Counter({1: 5, 2: 4, 3: 3, 4: 2})
    assert solve.ranked_ids(counts, PICKED) == (1, 2, 3, 4)


def test_ranked_ids_allows_exactly_pick_count() -> None:
    """Exactly pick_count distinct IDs is accepted."""
    counts = Counter({1: 1, 2: 2, 3: 3})
    assert solve.ranked_ids(counts, PICKED) == (3, 2, 1)


def test_ranked_ids_honours_pick_count() -> None:
    """The pick_count argument is not hard-coded."""
    assert solve.ranked_ids(Counter({5: 1}), 1) == (5,)
