"""Turning puzzle text into lines, blocks and numbers, and markup into plain text."""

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


def strip_tags(markup: str, *, name_prefix: str = "", replacement: str = "") -> str:
    """Every `<tag>` / `</tag>` whose name starts with `name_prefix` (any tag by default) replaced; text stays."""
    return re.sub(rf"</?(?=[A-Za-z]){re.escape(name_prefix)}[^<>]*>", replacement, markup)


def strip_elements(markup: str, name: str, *, replacement: str = "") -> str:
    """Every `<name>…</name>` element, content included, replaced."""
    tag = re.escape(name)
    return re.sub(rf"<{tag}>.*?</{tag}>", replacement, markup, flags=re.DOTALL)
