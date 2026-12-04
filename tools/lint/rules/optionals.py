"""NONE001: where an annotation, type alias or parameter default uses None as a value.

`X | None`, `Optional[X]`, `Union[..., None]` and a bare `None` annotation are findings; a function returning
exactly `None` and `Callable[..., None]` are not. Each finding carries its enclosing qualified name; findings outside
settings().lint.none_homes and not listed as `path::QualifiedName` in settings().lint.none_allowed are issues.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from typing import TypeIs

from config.settings import settings
from tools.lint.rules.scoped import ScopedFinding, kept_findings, scoped_issue


def _is_none(node: object) -> TypeIs[ast.Constant]:
    return isinstance(node, ast.Constant) and node.value is None


def _is_named(node: ast.Subscript, name: str) -> bool:
    match node.value:
        case ast.Name(id=found) | ast.Attribute(attr=found):
            return found == name
        case _:
            return False


def _optional_kinds(node: ast.AST) -> Iterator[str]:
    """How this annotation node makes a value optional: one kind, or none at all."""
    match node:
        case ast.BinOp(op=ast.BitOr(), left=left, right=right) if _is_none(left) or _is_none(right):
            yield "X | None"
        case ast.Subscript() if _is_named(node, "Optional"):
            yield "Optional[X]"
        case ast.Subscript(slice=ast.Tuple(elts=elements)) if _is_named(node, "Union"):
            if any(_is_none(element) for element in elements):
                yield "Union[..., None]"
        case _:
            return


def _annotation_findings(annotation: ast.expr, qualname: str) -> list[ScopedFinding]:
    if _is_none(annotation):
        return [ScopedFinding(annotation.lineno, qualname, "bare None annotation")]
    kinds = (kind for node in ast.walk(annotation) for kind in _optional_kinds(node))
    return [ScopedFinding(annotation.lineno, qualname, f"{kind} annotation") for kind in kinds]


def _signature_args(arguments: ast.arguments) -> list[ast.arg]:
    extras = [arg for arg in (arguments.vararg, arguments.kwarg) if isinstance(arg, ast.arg)]
    return [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs, *extras]


def _function_findings(function: ast.FunctionDef | ast.AsyncFunctionDef, qualname: str) -> list[ScopedFinding]:
    arguments = function.args
    annotations = [argument.annotation for argument in _signature_args(arguments) if argument.annotation]
    if function.returns and not _is_none(function.returns):
        annotations.append(function.returns)
    per_annotation = (_annotation_findings(annotation, qualname) for annotation in annotations)
    findings = [finding for annotation_findings in per_annotation for finding in annotation_findings]
    defaults = (*arguments.defaults, *arguments.kw_defaults)
    findings.extend(
        ScopedFinding(default.lineno, qualname, "default None") for default in defaults if _is_none(default)
    )
    return findings


def _qualify(scope: str, name: str) -> str:
    return f"{scope}.{name}" if scope else name


def _nested_statements(node: ast.AST) -> Iterator[ast.stmt]:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.stmt):
            yield child
        elif isinstance(child, ast.excepthandler | ast.match_case):
            yield from _nested_statements(child)


def _statement_findings(statement: ast.stmt, scope: str) -> Iterator[ScopedFinding]:
    match statement:
        case ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name):
            yield from _function_findings(statement, _qualify(scope, name))
            yield from _scope_findings(statement, _qualify(scope, name))
        case ast.ClassDef(name=name):
            yield from _scope_findings(statement, _qualify(scope, name))
        case ast.AnnAssign(target=target, annotation=annotation):
            yield from _annotation_findings(annotation, _qualify(scope, ast.unparse(target)))
        case ast.TypeAlias(name=ast.Name(id=name), value=aliased):
            yield from _annotation_findings(aliased, _qualify(scope, name))
        case _:
            yield from _scope_findings(statement, scope)


def _scope_findings(node: ast.AST, scope: str) -> Iterator[ScopedFinding]:
    for statement in _nested_statements(node):
        yield from _statement_findings(statement, scope)


def none_findings(source: str) -> list[ScopedFinding]:
    """Every None used as a value in annotations, type aliases and parameter defaults."""
    return list(_scope_findings(ast.parse(source), ""))


def none_issues(paths: list[str]) -> list[str]:
    """None used as a value outside its homes and the allowed scopes (NONE001 lines)."""
    lint = settings().lint
    hint = "use a concrete default, a never-function, a split function or a specific exception"
    kept = kept_findings(paths, lint.none_homes, lint.none_allowed, none_findings)
    return [scoped_issue(path, "NONE001", finding, hint) for path, finding in kept]
