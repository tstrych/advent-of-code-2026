"""The README's repository map: every tracked top-level folder, the expanded ones' subfolders, a day and key files.

A package describes itself with the first line of its `__init__.py` docstring; any other folder needs an entry in
settings().readme.folder_notes. A folder with neither raises MissingNoteError, so a new folder cannot land without a
line saying what it is for.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from config.settings import project_root, settings
from tools.process import git


class MissingNoteError(LookupError):
    """A folder in the map has no package docstring and no entry in settings().readme.folder_notes."""


def tracked_folders(tracked: Iterable[str], expanded: Iterable[str]) -> list[str]:
    """Top-level folders of the tracked files, each followed by its subfolders when it is in `expanded`."""
    opened = set(expanded)
    folders: set[str] = set()
    for path in tracked:
        parts = PurePosixPath(path).parts
        if len(parts) > 1:
            folders.add(parts[0])
        if len(parts) > 2 and parts[0] in opened:
            folders.add(f"{parts[0]}/{parts[1]}")
    return sorted(folders, key=lambda folder: (folder.startswith("."), folder))


def package_summary(init: Path) -> str:
    """The first line of an `__init__.py` docstring, without its full stop; MissingNoteError when it has none."""
    docstring = ast.get_docstring(ast.parse(init.read_text()))
    if docstring is None:
        raise MissingNoteError(f"{init} needs a docstring saying what its package is for")
    first_line, _, _ = docstring.partition("\n")
    return first_line.removesuffix(".")


def folder_summary(folder: str) -> str:
    """What the folder is for: its package docstring, else its note; MissingNoteError when it has neither."""
    init = project_root() / folder / "__init__.py"
    if init.is_file():
        return package_summary(init)
    note = settings().readme.folder_notes.get(folder)
    if note is not None:
        return note
    raise MissingNoteError(f"{folder}/ needs an __init__.py docstring or a line in settings().readme.folder_notes")


def day_rows() -> list[tuple[str, str]]:
    """The generic day folder and its parts, as every day has them."""
    readme = settings().readme
    folders = [readme.day_folder, *(f"{readme.day_folder}/{part}" for part in readme.day_parts)]
    return [(f"{folder}/", folder_summary(folder)) for folder in folders]


def map_rows(tracked: Iterable[str]) -> list[tuple[str, str]]:
    """(path, purpose) rows: folders in order, the generic day right after days/, then the key files."""
    readme = settings().readme
    rows: list[tuple[str, str]] = []
    for folder in tracked_folders(tracked, readme.expanded_folders):
        rows.append((f"{folder}/", folder_summary(folder)))
        if folder == PurePosixPath(readme.day_folder).parts[0]:
            rows.extend(day_rows())
    rows.extend(readme.file_notes.items())
    return rows


def table_cell(text: str) -> str:
    """Text safe inside a Markdown table cell."""
    return text.replace("|", r"\|")


def repo_map_block() -> str:
    """The map as a Markdown table, from the files git tracks."""
    rows = map_rows(git("ls-files").checked().splitlines())
    lines = ["| Path | What it is for |", "|---|---|"]
    lines.extend(f"| `{path}` | {table_cell(purpose)} |" for path, purpose in rows)
    return "\n".join(lines)
