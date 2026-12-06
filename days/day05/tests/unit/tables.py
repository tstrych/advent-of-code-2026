"""Text tables that keep test data short."""


def table(text: str) -> tuple[tuple[str, ...], ...]:
    """Split a block of text into rows of whitespace-separated words."""
    return tuple(tuple(row.split()) for row in text.strip().splitlines())


def numbers(text: str) -> frozenset[int]:
    """Read whitespace-separated integers into a set."""
    return frozenset(int(word) for word in text.split())
