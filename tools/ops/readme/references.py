"""Every reference in the checked documents (README.md, CLAUDE.md) resolves, so the docs cannot silently go stale.

Checked, per line of settings().readme.checked_documents (the kinds live in tools.ops.readme.reference_kinds):
- command names (`advent-of-code-...`): a console script, a prek hook id or a listed non-command name;
- paths in backticks whose first part is a top-level entry of the repo: they exist, or git ignores them (a day's
  input). Placeholders match anything: `<module>`, `NN` (dayNN, NN-<timestamp>) and a glob `*`;
- dotted modules in backticks (`tools.process`, `tools.runtime.fail(...)`): some prefix is a module or package;
- links: `[text](#anchor)` names a heading of the same document, `[text](FILE)` an existing file.
"""

from __future__ import annotations

from collections.abc import Iterator

from config.settings import project_root, settings
from lib.records import Record
from tools.ops.readme.commands import console_scripts
from tools.ops.readme.diagrams import declared_stages
from tools.ops.readme.reference_kinds import (
    code_spans,
    command_words,
    heading_anchor,
    is_module_span,
    link_targets,
    looks_like_path,
    module_exists,
    path_exists,
)
from tools.process import git


class BrokenReference(Record):
    """A reference on `line` of `document` that points at nothing."""

    document: str
    line: int
    reference: str
    problem: str

    def __str__(self) -> str:
        """`document:line reference: problem`."""
        return f"{self.document}:{self.line} `{self.reference}`: {self.problem}"


class Known(Record):
    """What a reference may name: command-like names, and the repo's top-level folders and files."""

    names: frozenset[str]
    top_level: frozenset[str]

    @classmethod
    def of_repo(cls) -> Known:
        """Console scripts, prek hook ids, listed non-command names; the first part of every tracked path."""
        readme = settings().readme
        hooks = declared_stages((project_root() / readme.hooks_source).read_text())
        tracked = git("ls-files").checked().splitlines()
        names = frozenset((*console_scripts(), *hooks, *readme.non_command_names))
        return cls(
            names=names,
            top_level=frozenset(path.partition("/")[0] for path in tracked),
        )


class Document(Record):
    """One checked document: its name and lines."""

    name: str
    lines: tuple[str, ...]

    @property
    def anchors(self) -> frozenset[str]:
        """The anchors of every Markdown heading."""
        headings = (line.lstrip("#") for line in self.lines if line.startswith("#"))
        return frozenset(map(heading_anchor, headings))

    def broken(self, known: Known) -> Iterator[BrokenReference]:
        """Every reference in the document that points at nothing."""
        for number, line in enumerate(self.lines, start=1):
            for problem, reference in self._line_problems(line, known):
                yield BrokenReference(document=self.name, line=number, reference=reference, problem=problem)

    def _line_problems(self, line: str, known: Known) -> Iterator[tuple[str, str]]:
        for word in command_words(line):
            if word not in known.names:
                yield "no such command, hook or name", word
        for span in code_spans(line):
            if looks_like_path(span, known.top_level) and not path_exists(span):
                yield "no such path", span
            if is_module_span(span) and not module_exists(span):
                yield "no such module", span
        for target in link_targets(line):
            yield from self._link_problems(target)

    def _link_problems(self, target: str) -> Iterator[tuple[str, str]]:
        if target.startswith("#") and target[1:] not in self.anchors:
            yield "no such heading", target
        local = not target.startswith(("#", "http://", "https://", "mailto:"))
        if local and not (project_root() / target.partition("#")[0]).exists():
            yield "no such file", target


def broken_references() -> list[BrokenReference]:
    """Every broken reference in settings().readme.checked_documents."""
    known = Known.of_repo()
    documents = (
        Document(name=name, lines=tuple((project_root() / name).read_text().splitlines()))
        for name in settings().readme.checked_documents
    )
    return [broken for document in documents for broken in document.broken(known)]
