"""Turning puzzle text into lines, blocks and numbers, and markup into plain text."""

from __future__ import annotations

import re


def ints(text: str) -> list[int]:
    """All integers in a string (handles negatives)."""
    return [int(token) for token in re.findall(r"-?\d+", text)]


def lines(text: str) -> list[str]:
    """The input's lines, leading and trailing blank lines dropped; blank lines inside are kept as ""."""
    return text.strip("\n").split("\n")


def blocks(text: str) -> list[str]:
    """The input split on blank lines, leading and trailing newlines dropped."""
    return text.strip("\n").split("\n\n")


def collapsed(text: str) -> str:
    """The text with every run of whitespace turned into one space, none at either end."""
    return " ".join(text.split())


def strip_tags(markup: str, *, name_prefix: str = "", replacement: str = "") -> str:
    """Every `<tag>` / `</tag>` whose name starts with `name_prefix` (any tag by default) replaced; text stays."""
    return re.sub(rf"</?(?=[A-Za-z]){re.escape(name_prefix)}[^<>]*>", replacement, markup)


def strip_elements(markup: str, name: str, *, replacement: str = "") -> str:
    """Every `<name>…</name>` element, content included, replaced."""
    tag = re.escape(name)
    return re.sub(rf"<{tag}>.*?</{tag}>", replacement, markup, flags=re.DOTALL)
