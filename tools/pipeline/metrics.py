"""Size and quality metrics of one day's code, for the daily email.

Counts every Python module in days/dayNN/solution except a docstring-only `__init__.py`: files, non-blank lines,
functions, classes and the longest function, plus the quality-gate verdict for the folder.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from itertools import chain
from typing import TypeIs

from config.settings import project_root
from tools.day_files import solution_dir
from tools.lint.quality import collect_issues


@dataclass(frozen=True)
class CodeStats:
    """How much code a day needed and how clean it is."""

    files: int
    lines: int
    functions: int
    classes: int
    longest_function: int
    quality_issues: int

    def describe(self) -> list[str]:
        """Email lines for the code section."""
        quality = "clean" if self.quality_issues == 0 else f"{self.quality_issues} issue(s)"
        return [
            "Code:",
            f"  {self.files} file(s) · {self.lines} lines (non-blank) · {self.functions} functions · "
            f"{self.classes} classes · longest function {self.longest_function} lines",
            f"  quality gate (ruff, mypy --strict, wemake, no comments): {quality}",
        ]


def is_code(filename: str, source: str) -> bool:
    """Every module counts except an `__init__.py` holding nothing but (at most) its docstring."""
    if filename != "__init__.py":
        return True
    tree = ast.parse(source)
    docstring_statements = int(ast.get_docstring(tree) is not None)
    return len(tree.body) > docstring_statements


def _span(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    last_line = node.end_lineno or node.lineno
    return last_line - node.lineno + 1


def _is_function(node: ast.AST) -> TypeIs[ast.FunctionDef | ast.AsyncFunctionDef]:
    return isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)


def _function_lengths(tree: ast.Module) -> list[int]:
    return [_span(node) for node in ast.walk(tree) if _is_function(node)]


def _class_count(tree: ast.Module) -> int:
    return sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))


def _nonblank_lines(source: str) -> int:
    return sum(1 for line in source.splitlines() if line.strip())


def code_stats(day: int) -> CodeStats:
    """Measure days/dayNN/solution."""
    folder = solution_dir(day)
    all_sources = {module.name: module.read_text() for module in sorted(folder.glob("*.py"))}
    sources = [source for filename, source in all_sources.items() if is_code(filename, source)]
    trees = [ast.parse(source) for source in sources]
    lengths = list(chain.from_iterable(map(_function_lengths, trees)))
    return CodeStats(
        files=len(sources),
        lines=sum(map(_nonblank_lines, sources)),
        functions=len(lengths),
        classes=sum(map(_class_count, trees)),
        longest_function=max(lengths, default=0),
        quality_issues=len(collect_issues([str(folder.relative_to(project_root()))], fix=False)),
    )


def format_duration(seconds: float) -> str:
    """Compact duration like 2m 05s or 41s."""
    minutes, remainder = divmod(round(seconds), 60)
    return f"{minutes}m {remainder:02d}s" if minutes else f"{remainder}s"
