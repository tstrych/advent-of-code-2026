"""FALSY001: a falsy literal standing in for "no value" (a defaulted parameter tested for truth, or a mixed return)."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from tools.lint import falsy, rules
from tools.lint.optionals import ScopedFinding

pytestmark = pytest.mark.unit

FALSY_SOURCE = textwrap.dedent(
    """
    def tail(output: str, keep_chars: int = 0) -> str:
        return output[-keep_chars:] if keep_chars else output


    def emit(answer: str, note: str = "") -> None:
        if not note:
            return
        print(answer, note)


    def scaled(value: float, factor: float = 0.0) -> float:
        return value * (factor or 1.0)


    def honest_default(count: int = 0) -> int:
        return count + 1


    def label(name: str) -> str:
        if name.startswith("_"):
            return ""
        return name.upper()


    def total(values: list[int]) -> int:
        if not values:
            return 0
        return sum(values)


    def constant_choices(flag: bool) -> str:
        if flag:
            return "yes"
        return ""


    class Box:
        def size(self, extra: int = 0) -> int:
            while extra:
                extra -= 1
            return 1


    def outer() -> list[str]:
        def inner(word: str) -> str:
            return word or ""
        return []
    """,
)


def test_finds_tested_defaults_and_mixed_returns() -> None:
    """Defaults of 0 / "" / 0.0 tested for truth, and str/int functions mixing a literal "" or 0 with values."""
    found = [(finding.qualname, finding.line, finding.message) for finding in falsy.falsy_findings(FALSY_SOURCE)]
    assert found == [
        ("tail", 2, "parameter keep_chars defaults to 0 and is tested for truth"),
        ("emit", 6, "parameter note defaults to '' and is tested for truth"),
        ("scaled", 12, "parameter factor defaults to 0.0 and is tested for truth"),
        ("label", 22, "returns '' in one branch and a computed str in another"),
        ("total", 28, "returns 0 in one branch and a computed int in another"),
        ("Box.size", 39, "parameter extra defaults to 0 and is tested for truth"),
    ]


def test_issue_line_format() -> None:
    """The issue names the code, the scope, what was found and the way out."""
    finding = ScopedFinding(line=3, qualname="emit", message="parameter note defaults to '' and is tested for truth")
    issue = rules.scoped_issue(Path("tools/x.py"), "FALSY001", finding, "use a variant")
    assert issue == "tools/x.py:3 FALSY001 emit: parameter note defaults to '' and is tested for truth; use a variant"


def test_repo_is_clean() -> None:
    """Every falsy stand-in in tools/ and lib/ was replaced (or allowed by name)."""
    assert not falsy.falsy_issues(["tools", "lib", ".claude/hooks"])
