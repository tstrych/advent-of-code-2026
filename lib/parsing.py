"""Turning puzzle text into lines, blocks and numbers."""

from __future__ import annotations

import re


def ints(text: str) -> list[int]:
    """All integers in a string (handles negatives)."""
    return [int(token) for token in re.findall(r"-?\d+", text)]


def lines(text: str) -> list[str]:
    """Non-empty-trimmed lines of the input."""
    return text.strip("\n").split("\n")


def blocks(text: str) -> list[str]:
    """Split on blank lines."""
    return text.strip("\n").split("\n\n")
