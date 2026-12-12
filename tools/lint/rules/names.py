"""NAME001 and NAME002: a module says what it is responsible for, and one public name means one thing.

NAME001: a module or package named like settings().lint.forbidden_module_names (utils, helpers, common, ...),
unless its path is listed in settings().lint.module_name_allowed.
NAME002: a public top-level function or class defined in two modules of one namespace. Each folder matching
settings().lint.name_namespaces (every days/dayNN) is a namespace of its own, the rest of the repo is one;
names matching settings().lint.shared_names (main, parse, part1, test_*, ...) are entry-point conventions.
"""

from __future__ import annotations

import ast
import fnmatch
from collections import defaultdict
from collections.abc import Iterable
from pathlib import PurePosixPath

from config.settings import repo_relative, settings
from lib.records import Record
from tools.lint.rules.scoped import Line
from tools.lint.sources import python_files

type Patterns = Iterable[str]
type Sources = dict[str, str]
type Place = tuple[str, Line]
type PlacesByName = dict[tuple[str, str], list[Place]]


class Clash(Record):
    """`name`, defined at `path:line`, is also defined in `other`."""

    path: str
    line: Line
    name: str
    other: str


def forbidden_parts(relative_path: str, forbidden: Iterable[str]) -> list[str]:
    """The forbidden words among the module's own name and the packages above it."""
    module = PurePosixPath(relative_path)
    own_name = [] if module.stem == "__init__" else [module.stem]
    named = [*module.parent.parts, *own_name]
    return [part for part in named if part in set(forbidden)]


def module_name_issue(relative_path: str, word: str) -> str:
    """The NAME001 line for one forbidden word."""
    return (
        f"{relative_path}:1 NAME001 module or package name '{word}' says nothing about its responsibility; "
        "name it after what it holds"
    )


def module_name_issues(paths: list[str]) -> list[str]:
    """Modules and packages under `paths` named utils, helpers, common, ... (NAME001 lines)."""
    lint = settings().lint
    checked = [repo_relative(path) for path in python_files(paths)]
    allowed = set(lint.module_name_allowed)
    found = [
        (path, word)
        for path in checked
        if path not in allowed
        for word in forbidden_parts(path, lint.forbidden_module_names)
    ]
    return sorted({module_name_issue(path, word) for path, word in found})


def public_definitions(source: str) -> list[tuple[Line, str]]:
    """(line, name) of every top-level function and class whose name does not start with `_`."""
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    statements = ast.parse(source).body
    defined = [statement for statement in statements if isinstance(statement, definitions)]
    return [(statement.lineno, statement.name) for statement in defined if not statement.name.startswith("_")]


def _namespace(relative_path: str, namespaces: Iterable[str]) -> str:
    """The folder matching one of `namespaces` that holds the module, or the repo itself."""
    parts = PurePosixPath(relative_path).parts
    for pattern in namespaces:
        depth = len(PurePosixPath(pattern).parts)
        folder = PurePosixPath(*parts[:depth])
        if len(parts) > depth and folder.full_match(pattern):
            return str(folder)
    return "."


def _is_shared(name: str, shared: Iterable[str]) -> bool:
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in shared)


def _places_by_name(sources: Sources, namespaces: Patterns, shared: Patterns) -> PlacesByName:
    places: PlacesByName = defaultdict(list)
    for path, source in sources.items():
        namespace = _namespace(path, namespaces)
        for line, name in public_definitions(source):
            if not _is_shared(name, shared):
                places[namespace, name].append((path, line))
    return places


def _clashes_of(name: str, places: list[Place]) -> list[Clash]:
    paths = [path for path, _ in places]
    found: list[Clash] = []
    for path, line in places:
        found.extend(
            Clash(
                path=path,
                line=line,
                name=name,
                other=other,
            )
            for other in paths
            if other != path
        )
    return found


def clashes(sources: Sources, namespaces: Patterns, shared: Patterns) -> list[Clash]:
    """Every definition whose public name another module of the same namespace defines too."""
    places = _places_by_name(sources, namespaces, shared)
    found: list[Clash] = []
    for (_, name), name_places in places.items():
        found.extend(_clashes_of(name, name_places))
    return found


def clash_issue(clash: Clash) -> str:
    """The NAME002 line for one clash."""
    return (
        f"{clash.path}:{clash.line} NAME002 {clash.name} is also defined in {clash.other}; "
        "give each a name that says how it differs (or merge them)"
    )


def duplicate_name_issues() -> list[str]:
    """Public names defined in two modules of one namespace, over the whole repository (NAME002 lines)."""
    lint = settings().lint
    sources = {repo_relative(path): path.read_text() for path in python_files(list(lint.repo_paths))}
    return [clash_issue(clash) for clash in clashes(sources, lint.name_namespaces, lint.shared_names)]
