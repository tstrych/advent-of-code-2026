"""Findings tied to a qualified name, so one scope can be allowed by `path::QualifiedName` in settings().lint."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from tools.lint.sources import checked_files, relative


@dataclass(frozen=True)
class ScopedFinding:
    """One finding of a custom rule: its line, the enclosing qualified name, and what was found there."""

    line: int
    qualname: str
    message: str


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
        relative_path = relative(path)
        findings = analyse(path.read_text())
        unlisted = [finding for finding in findings if not is_allowed(relative_path, finding.qualname, allowed)]
        kept.extend((path, finding) for finding in unlisted)
    return kept


def scoped_issue(path: Path, code: str, finding: ScopedFinding, hint: str) -> str:
    """The issue line for one scoped finding: `path:line CODE QualifiedName: message; hint`."""
    where = f"{path}:{finding.line}"
    return f"{where} {code} {finding.qualname}: {finding.message}; {hint}"
