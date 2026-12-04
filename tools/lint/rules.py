"""Custom ast rules: module constants live in config/ (CONST001), and None never stands in for a value (NONE001).

CONST001: a module-level assignment to an UPPER_CASE (or _UPPER_CASE) name, outside settings().lint.constant_homes.
NONE001: `X | None`, `Optional[X]`, `Union[..., None]` or a bare `None` in an annotation or type alias (a function
returning exactly `None` is fine), or a parameter defaulting to None, outside settings().lint.none_homes and not
listed as `path::QualifiedName` in settings().lint.none_allowed.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath

from config.settings import project_root, settings
from tools.lint.comments import python_files
from tools.lint.optionals import ScopedFinding, none_findings

type Line = int


def _relative(path: Path) -> str:
    return path.relative_to(project_root()).as_posix()


def _in_homes(relative: str, patterns: Iterable[str]) -> bool:
    return any(PurePosixPath(relative).full_match(pattern) for pattern in patterns)


def checked_files(paths: list[str], homes: Iterable[str]) -> list[Path]:
    """The Python files under `paths` that are not inside one of the `homes` glob patterns."""
    return [path for path in python_files(paths) if not _in_homes(_relative(path), homes)]


def is_constant_name(name: str) -> bool:
    """UPPER_CASE or _UPPER_CASE, not a dunder such as __all__."""
    bare = name.lstrip("_")
    return bare == bare.upper() and any(char.isalpha() for char in bare)


def _assigned_names(statement: ast.stmt) -> list[ast.Name]:
    match statement:
        case ast.Assign(targets=targets):
            candidates = list(targets)
        case ast.AnnAssign(target=target):
            candidates = [target]
        case _:
            return []
    sequences = [target for target in candidates if isinstance(target, ast.Tuple | ast.List)]
    unpacked = [element for target in sequences for element in target.elts]
    return [target for target in (*candidates, *unpacked) if isinstance(target, ast.Name)]


def constant_findings(source: str) -> list[tuple[Line, str]]:
    """(line, name) of every module-level constant assignment."""
    module = ast.parse(source)
    named = (name for statement in module.body for name in _assigned_names(statement))
    return [(name.lineno, name.id) for name in named if is_constant_name(name.id)]


def const_issue(path: str, line: Line, name: str) -> str:
    """The CONST001 line for one constant."""
    return f"{path}:{line} CONST001 module constant {name} belongs in config/ (or days/NN/solution/constants.py)"


def const_issues(paths: list[str]) -> list[str]:
    """Module constants outside their homes."""
    files = checked_files(paths, settings().lint.constant_homes)
    found = ((str(path), constant_findings(path.read_text())) for path in files)
    return [const_issue(path, line, name) for path, findings in found for line, name in findings]


def is_allowed(relative: str, qualname: str, allowed: Iterable[str]) -> bool:
    """Whether `relative::qualname` is listed in `allowed`."""
    return f"{relative}::{qualname}" in set(allowed)


def kept_findings(
    paths: list[str],
    homes: Iterable[str],
    allowed: Iterable[str],
    analyse: Callable[[str], list[ScopedFinding]],
) -> list[tuple[Path, ScopedFinding]]:
    """(file, finding) for each file outside `homes`, unless `path::QualifiedName` is listed in `allowed`."""
    kept: list[tuple[Path, ScopedFinding]] = []
    for path in checked_files(paths, homes):
        relative = _relative(path)
        findings = analyse(path.read_text())
        unlisted = [finding for finding in findings if not is_allowed(relative, finding.qualname, allowed)]
        kept.extend((path, finding) for finding in unlisted)
    return kept


def scoped_issue(path: Path, code: str, finding: ScopedFinding, hint: str) -> str:
    """The issue line for one scoped finding: `path:line CODE QualifiedName: message; hint`."""
    where = f"{path}:{finding.line}"
    return f"{where} {code} {finding.qualname}: {finding.message}; {hint}"


def none_issues(paths: list[str]) -> list[str]:
    """None used as a value outside its homes and the allowed scopes (NONE001 lines)."""
    lint = settings().lint
    hint = "use a concrete default, a never-function, a split function or a specific exception"
    kept = kept_findings(paths, lint.none_homes, lint.none_allowed, none_findings)
    return [scoped_issue(path, "NONE001", finding, hint) for path, finding in kept]
