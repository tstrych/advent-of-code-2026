"""CONST001: a module-level UPPER_CASE (or _UPPER_CASE) assignment outside settings().lint.constant_homes."""

from __future__ import annotations

import ast

from config.settings import settings
from tools.lint.rules.scoped import Line
from tools.lint.sources import checked_files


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
