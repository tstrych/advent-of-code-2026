"""Input analysis for day 01: frequency distribution of IDs and ties near the top and bottom."""

from collections import Counter

from days.day01.solution.constants import EDGE_COUNT


def explore(text: str) -> str:
    """Summarise ID frequencies: distinct count, top and bottom entries."""
    id_counts = Counter(int(token) for token in text.split())
    ranked = id_counts.most_common()
    distinct_total = len(id_counts)
    top_entries = ranked[:EDGE_COUNT]
    bottom_entries = ranked[-EDGE_COUNT:]
    return "\n".join(
        [
            f"distinct ids: {distinct_total}",
            f"top: {top_entries}",
            f"bottom: {bottom_entries}",
        ],
    )
