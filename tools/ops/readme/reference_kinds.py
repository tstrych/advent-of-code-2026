"""The kinds of reference a document line holds (commands, paths, modules, links) and whether each resolves."""

from __future__ import annotations

from itertools import groupby

from config.settings import project_root, settings
from tools.process import git


def _in_command(character: str) -> bool:
    return character.isalnum() or character == "-"


def command_words(line: str) -> list[str]:
    """Every `advent-of-code-<name>` word in the line (a bare prefix or a `-*` wildcard is no command)."""
    runs = groupby(line, key=_in_command)
    words = ("".join(characters) for is_word, characters in runs if is_word)
    prefix = settings().readme.command_prefix
    return [word for word in words if word.startswith(prefix) and not word.endswith("-")]


def code_spans(line: str) -> list[str]:
    """The texts between pairs of backticks."""
    return line.split("`")[1::2]


def as_glob(span: str) -> str:
    """A path span with its placeholders turned into glob stars: `days/dayNN/<x>.py` -> `days/day*/*.py`."""
    globbed = span.rstrip("/").replace("NN", "*")
    while "<" in globbed and ">" in globbed:
        before, _, rest = globbed.partition("<")
        _, _, after = rest.partition(">")
        globbed = f"{before}*{after}"
    return globbed


def looks_like_path(span: str, top_level: frozenset[str]) -> bool:
    """A span without spaces whose first part is a top-level folder or file of the repo."""
    first, _, rest = span.partition("/")
    suffixes = settings().readme.path_suffixes
    return " " not in span and first in top_level and bool(rest or span.endswith(suffixes))


def ignore_query(span: str) -> str:
    """The concrete path to ask git about: placeholders filled in, a folder's trailing slash kept.

    A folder-only pattern (`days/*/input/`) matches a path that does not exist only when it ends in a slash.
    """
    concrete = as_glob(span).replace("*", "x")
    return f"{concrete}/" if span.endswith("/") else concrete


def path_exists(span: str) -> bool:
    """The path (placeholders as globs) matches a file or folder, or git ignores it."""
    if any(project_root().glob(as_glob(span))):
        return True
    return git("check-ignore", "-q", "--no-index", ignore_query(span)).succeeded


def is_module_span(span: str) -> bool:
    """A dotted name under a top-level package (`tools.process`), not a file name like `tests.json`."""
    readme = settings().readme
    return span.startswith(readme.module_roots) and not span.endswith(readme.path_suffixes)


def module_exists(span: str) -> bool:
    """Some dotted prefix of `tools.runtime.fail(message)` is a module file or a package."""
    dotted = span.partition("(")[0].split(".")
    root = project_root()
    for size in range(len(dotted), 1, -1):
        candidate = root.joinpath(*dotted[:size])
        if candidate.with_suffix(".py").is_file() or candidate.is_dir():
            return True
    return False


def _in_anchor(character: str) -> bool:
    return character.isalnum() or character in " -_"


def heading_anchor(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces as hyphens."""
    lowered = heading.strip().lower()
    return "".join(filter(_in_anchor, lowered)).replace(" ", "-")


def link_targets(line: str) -> list[str]:
    """The targets of Markdown links `[text](target)` on the line."""
    return [part.partition(")")[0] for part in line.split("](")[1:]]
