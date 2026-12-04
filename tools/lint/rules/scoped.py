"""Findings tied to a qualified name, so one scope can be allowed by `path::QualifiedName` in settings().lint."""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from config.settings import repo_relative
from tools.lint.sources import checked_files

type Line = int


@dataclass(frozen=True)
class ScopedFinding:
    """One finding of a custom rule: its line, the enclosing qualified name, and what was found there."""

    line: Line
    qualname: str
    message: str


def qualify(scope: str, name: str) -> str:
    """`scope.name`, or just `name` at module level (empty scope)."""
    return f"{scope}.{name}" if scope else name


def _child_statements(node: ast.AST) -> Iterator[ast.stmt]:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.stmt):
            yield child
        elif isinstance(child, ast.excepthandler | ast.match_case):
            yield from _child_statements(child)


def scoped_statements(node: ast.AST, scope: str) -> Iterator[tuple[str, ast.stmt]]:
    """Every statement under `node`, each with the qualified name of its enclosing function or class."""
    for statement in _child_statements(node):
        yield scope, statement
        match statement:
            case ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name):
                yield from scoped_statements(statement, qualify(scope, name))
            case _:
                yield from scoped_statements(statement, scope)


def is_allowed(relative_path: str, qualname: str, allowed: Iterable[str]) -> bool:
    """Whether `relative_path::qualname` is listed in `allowed`."""
    return f"{relative_path}::{qualname}" in set(allowed)


def kept_findings(
    paths: list[str],
    homes: Iterable[str],
    allowed: Iterable[str],
    analyse: Callable[[str], list[ScopedFinding]],
) -> list[tuple[Path, ScopedFinding]]:
    """(file, finding) for each file outside `homes`, unless `path::QualifiedName` is listed in `allowed`."""
    kept: list[tuple[Path, ScopedFinding]] = []
    for path in checked_files(paths, homes):
        relative_path = repo_relative(path)
        findings = analyse(path.read_text())
        unlisted = [finding for finding in findings if not is_allowed(relative_path, finding.qualname, allowed)]
        kept.extend((path, finding) for finding in unlisted)
    return kept


def scoped_issue(path: Path, code: str, finding: ScopedFinding, hint: str) -> str:
    """The issue line for one scoped finding: `path:line CODE QualifiedName: message; hint`."""
    where = f"{path}:{finding.line}"
    return f"{where} {code} {finding.qualname}: {finding.message}; {hint}"
