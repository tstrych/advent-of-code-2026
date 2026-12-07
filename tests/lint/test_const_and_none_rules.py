"""The custom ast rules of advent-of-code-lint: module constants (CONST001) and None as a value (NONE001)."""

from __future__ import annotations

import textwrap

import pytest

from config.settings import project_root, settings
from tools.lint import sources
from tools.lint.rules import constants, optionals, scoped

pytestmark = pytest.mark.unit

CONSTANTS_SOURCE = textwrap.dedent(
    """
    import os

    LIMIT = 3
    _PRIVATE_LIMIT: int = 4
    FIRST, second = 1, 2
    __all__ = ["x"]
    lower_name = 5
    type Alias = int


    class Holder:
        INSIDE = 6


    def make() -> int:
        LOCAL = 7
        return LOCAL
    """,
)

NONE_SOURCE = textwrap.dedent(
    """
    from typing import Optional

    type MaybeInt = int | None


    def returns_nothing(count: int = 0) -> None:
        print(count)


    def optional_arg(value: int | None) -> int:
        return 0


    def defaulted(value: int = None) -> Optional[int]:
        return value


    class Box:
        content: None | str

        def method(self, callback: Callable[[int], None]) -> str | None:
            return ""


    def outer() -> None:
        def inner(flag: bool | None = None) -> None:
            pass
    """,
)


class TestConstants:
    """CONST001: module-level UPPER_CASE names."""

    def test_finds_module_level_upper_case_names(self) -> None:
        """Plain, annotated, private and tuple-unpacked constants; not dunders, classes or locals."""
        found = constants.constant_findings(CONSTANTS_SOURCE)
        assert [name for _, name in found] == ["LIMIT", "_PRIVATE_LIMIT", "FIRST"]
        assert found[0] == (4, "LIMIT")

    def test_homes_are_exempt(self) -> None:
        """config/ is the home of constants, so the stage reports nothing there."""
        assert not constants.const_issues(["config"])

    def test_issue_line_format(self) -> None:
        """The issue names the code, the constant and where it belongs."""
        issue = constants.const_issue("lib/x.py", 4, "LIMIT")
        assert (
            issue == "lib/x.py:4 CONST001 module constant LIMIT belongs in config/ (or days/NN/solution/constants.py)"
        )


class TestNone:
    """NONE001: None in annotations and defaults."""

    def test_reports_each_optional_and_default(self) -> None:
        """Every optional annotation or None default, with its enclosing qualified name."""
        found = [(finding.qualname, finding.line) for finding in optionals.none_findings(NONE_SOURCE)]
        assert found == [
            ("MaybeInt", 4),
            ("optional_arg", 11),
            ("defaulted", 15),
            ("defaulted", 15),
            ("Box.content", 20),
            ("Box.method", 22),
            ("outer.inner", 27),
            ("outer.inner", 27),
        ]

    def test_procedures_and_callables_are_fine(self) -> None:
        """`-> None` of a procedure and `Callable[..., None]` are not optional values."""
        source = "def run(callback: Callable[[], None]) -> None:\n    callback()\n"
        assert not optionals.none_findings(source)

    def test_bare_none_annotation(self) -> None:
        """An argument annotated as exactly None is reported."""
        findings = optionals.none_findings("def take(nothing: None) -> int:\n    return 0\n")
        assert [finding.qualname for finding in findings] == ["take"]

    def test_homes_are_exempt(self) -> None:
        """Files inside the None homes are skipped, files outside them are checked."""
        homes = settings().lint.none_homes
        this_test, checked_module = "tests/lint/test_const_and_none_rules.py", "tools/lint/rules/constants.py"
        assert (project_root() / this_test).is_file()
        assert not sources.checked_files([this_test], homes)
        assert sources.checked_files([checked_module], homes)

    def test_allowed_names_are_skipped(self) -> None:
        """A `path::QualifiedName` entry silences exactly that scope."""
        assert scoped.is_allowed("lib/x.py", "Box.method", ("lib/x.py::Box.method",))
        assert not scoped.is_allowed("lib/x.py", "Box.method", ("lib/x.py::Box",))
