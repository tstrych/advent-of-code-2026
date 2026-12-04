"""FALSY001: a falsy literal standing in for "no value", outside settings().lint.falsy_homes / falsy_allowed.

Two precise patterns, both in plain ast:
  - a parameter defaulting to 0, 0.0 or "" that the function body tests for truth (`if x`, `not x`, `x or y`,
    `a if x else b`, `while x`): the default means "not given", so it wants a variant, a split function or
    argparse presence handling instead;
  - a function annotated `-> str` that returns a literal "" in one branch and a computed value in another: the
    literal means "nothing", so it wants a typed result or an exception instead. Integer returns are left alone:
    0 is the honest result of counting or summing nothing.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable, Iterator

from config.settings import settings
from tools.lint.rules.scoped import ScopedFinding, kept_findings, scoped_issue

type Function = ast.FunctionDef | ast.AsyncFunctionDef


def _is_falsy_literal(node: ast.AST) -> bool:
    match node:
        case ast.Constant(value=bool()):
            return False
        case ast.Constant(value=int() | float() | str() as literal):
            return not literal
        case _:
            return False


def _own_nodes(function: Function) -> Iterator[ast.AST]:
    """Every node of the function body, without descending into nested functions, lambdas or classes."""
    pending: list[ast.AST] = list(function.body)
    while pending:
        node = pending.pop()
        yield node
        nested = isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda | ast.ClassDef)
        pending.extend([] if nested else ast.iter_child_nodes(node))


def _truth_tests(node: ast.AST) -> list[ast.expr]:
    match node:
        case ast.If(test=test) | ast.While(test=test) | ast.IfExp(test=test):
            return [test]
        case ast.BoolOp(values=operands):
            return list(operands)
        case ast.UnaryOp(op=ast.Not(), operand=operand):
            return [operand]
        case ast.comprehension(ifs=conditions):
            return list(conditions)
        case _:
            return []


def _tested_names(function: Function) -> set[str]:
    tests = (test for node in _own_nodes(function) for test in _truth_tests(node))
    return {test.id for test in tests if isinstance(test, ast.Name)}


def _defaulted(arguments: ast.arguments) -> Iterator[tuple[ast.arg, ast.expr]]:
    positional = [*arguments.posonlyargs, *arguments.args]
    defaulted_positional = positional[len(positional) - len(arguments.defaults) :]
    yield from zip(defaulted_positional, arguments.defaults, strict=True)
    keyword_defaults = zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True)
    yield from ((argument, default) for argument, default in keyword_defaults if default)


def _parameter_findings(function: Function, qualname: str) -> Iterator[ScopedFinding]:
    tested = _tested_names(function)
    for argument, default in _defaulted(function.args):
        if _is_falsy_literal(default) and argument.arg in tested:
            kind = f"parameter {argument.arg} defaults to {ast.unparse(default)} and is tested for truth"
            yield ScopedFinding(default.lineno, qualname, kind)


def _return_findings(function: Function, qualname: str) -> Iterator[ScopedFinding]:
    returned = function.returns
    if not (isinstance(returned, ast.Name) and returned.id == "str"):
        return
    statements = [node for node in _own_nodes(function) if isinstance(node, ast.Return)]
    expressions = [statement.value for statement in statements if statement.value]
    literal = [expression for expression in expressions if _is_falsy_literal(expression)]
    computed = any(not isinstance(expression, ast.Constant) for expression in expressions)
    if literal and computed:
        first = min(literal, key=lambda expression: expression.lineno)
        kind = f"returns {ast.unparse(first)} in one branch and a computed {returned.id} in another"
        yield ScopedFinding(first.lineno, qualname, kind)


def _functions(body: Iterable[ast.stmt], scope: str) -> Iterator[tuple[str, Function]]:
    for statement in body:
        if isinstance(statement, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            qualname = f"{scope}.{statement.name}" if scope else statement.name
            if not isinstance(statement, ast.ClassDef):
                yield qualname, statement
            yield from _functions(statement.body, qualname)


def falsy_findings(source: str) -> list[ScopedFinding]:
    """Every falsy stand-in in the source, in line order."""
    functions = _functions(ast.parse(source).body, "")
    found = [
        finding
        for qualname, function in functions
        for finding in (*_parameter_findings(function, qualname), *_return_findings(function, qualname))
    ]
    return sorted(found, key=lambda finding: finding.line)


def falsy_issues(paths: list[str]) -> list[str]:
    """Falsy stand-ins outside their homes and the allowed scopes (FALSY001 lines)."""
    lint = settings().lint
    hint = "use a typed variant, a split function, argparse presence handling or a specific exception"
    kept = kept_findings(paths, lint.falsy_homes, lint.falsy_allowed, falsy_findings)
    return [scoped_issue(path, "FALSY001", finding, hint) for path, finding in kept]
