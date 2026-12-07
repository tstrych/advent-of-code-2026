"""HTML -> markdown for Advent of Code puzzle pages: only the <article> elements, keeping examples and emphasis."""

from __future__ import annotations

from html.parser import HTMLParser
from typing import ClassVar

type TagMarkdown = tuple[tuple[str, str], ...]


class ArticleToMarkdown(HTMLParser):
    """Minimal <article> -> markdown. Keeps <pre> blocks (examples) and <em> (often the expected answer)."""

    opening_markdown: ClassVar[TagMarkdown] = (
        ("h2", "\n## "),
        ("p", "\n"),
        ("li", "\n- "),
        ("em", "**"),
        ("pre", "\n```\n"),
    )
    closing_markdown: ClassVar[TagMarkdown] = (("h2", "\n"), ("p", "\n"), ("em", "**"), ("pre", "```\n"))

    def __init__(self) -> None:
        """Start with empty output, outside any <article> or <pre>."""
        super().__init__()
        self.out: list[str] = []
        self.depth = 0
        self.in_pre = False

    def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        """Emit the opening markdown for a tag inside an <article>."""
        if tag == "article":
            self.depth += 1
        if not self.depth:
            return
        self.out.append(self._markdown(tag, self.opening_markdown))
        self.in_pre |= tag == "pre"

    def handle_endtag(self, tag: str) -> None:
        """Emit the closing markdown for a tag inside an <article>."""
        if not self.depth:
            return
        if tag == "pre":
            self.in_pre = False
        self.out.append(self._markdown(tag, self.closing_markdown))
        if tag == "article":
            self.depth -= 1

    def handle_data(self, text: str) -> None:
        """Keep text that is inside an <article>."""
        if self.depth:
            self.out.append(text)

    def markdown(self) -> str:
        """The converted text so far: runs of blank lines collapsed to one, ending in a single newline."""
        text = "".join(self.out)
        while "\n\n\n" in text:
            text = text.replace("\n\n\n", "\n\n")
        return f"{text.strip()}\n"

    def _markdown(self, tag: str, table: TagMarkdown) -> str:
        """Markdown for a tag; inline <code> becomes `backticks`, except inside a fenced <pre> block."""
        if tag == "code":
            return "" if self.in_pre else "`"
        return dict(table).get(tag, "")
