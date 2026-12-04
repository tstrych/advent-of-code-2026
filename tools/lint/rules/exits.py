"""EXIT001: the process stops only through tools.runtime's fail / exit_with (settings().lint.exit_homes).

Flagged: a call of an attribute named `exit` or `_exit` (parser.exit, sys.exit, os._exit), the `exit` / `quit`
builtins, and any use of the name SystemExit (raised or caught).
"""

from __future__ import annotations

import ast
from collections.abc import Iterator

from config.settings import settings
from tools.lint.rules.scoped import Line
from tools.lint.sources import checked_files


def _ways_out(node: ast.expr) -> Iterator[str]:
    """How this expression stops the process: one description, or none at all."""
    match node:
        case ast.Call(func=ast.Attribute(attr="exit" | "_exit" as method, value=owner)):
            yield f"{ast.unparse(owner)}.{method}"
        case ast.Call(func=ast.Name(id="exit" | "quit" as builtin)):
            yield builtin
        case ast.Name(id="SystemExit"):
            yield "SystemExit"
        case _:
            return


def exit_findings(source: str) -> list[tuple[Line, str]]:
    """(line, what) of every process exit in the source, in line order."""
    nodes = ast.walk(ast.parse(source))
    expressions = [node for node in nodes if isinstance(node, ast.expr)]
    return sorted((node.lineno, way_out) for node in expressions for way_out in _ways_out(node))


def exit_issue(path: str, line: Line, way_out: str) -> str:
    """The EXIT001 line for one process exit."""
    return f"{path}:{line} EXIT001 {way_out}: stop through tools.runtime.fail(message) or exit_with(status)"


def exit_issues(paths: list[str]) -> list[str]:
    """Process exits outside their homes."""
    files = checked_files(paths, settings().lint.exit_homes)
    found = ((str(path), exit_findings(path.read_text())) for path in files)
    return [exit_issue(path, line, way_out) for path, findings in found for line, way_out in findings]
