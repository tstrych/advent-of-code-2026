"""NAME001 / NAME002: modules are named after their responsibility, and one public name means one thing."""

from __future__ import annotations

import textwrap

import pytest

from tools.lint.rules import names

pytestmark = pytest.mark.unit

FORBIDDEN = ("utils", "helpers", "common", "core")
NAMESPACES = ("days/*",)
SHARED = ("main", "parse", "part1", "part2", "brute[0-9]", "test_*")

FIRST_SOURCE = textwrap.dedent(
    """
    def load_answers() -> int:
        return 1


    class DayReport:
        pass


    def main() -> None:
        pass


    def _private() -> None:
        pass
    """
)
SECOND_SOURCE = textwrap.dedent(
    """
    class DayReport:
        pass


    def _private() -> None:
        pass


    def main() -> None:
        pass
    """
)
DAY_SOURCE = textwrap.dedent(
    """
    def parse(text: str) -> int:
        return 1


    def load_answers() -> int:
        return 2


    def test_parse() -> None:
        pass
    """
)


class TestModuleNames:
    """NAME001: utils, helpers, common, core, ... name no responsibility, as a module or as a package."""

    @pytest.mark.parametrize(
        ("relative", "found"),
        [
            ("tools/utils.py", ["utils"]),
            ("lib/common/grid.py", ["common"]),
            ("tools/helpers/__init__.py", ["helpers"]),
            ("tools/core_rules.py", []),
            ("lib/__init__.py", []),
            ("days/day01/solution/solve.py", []),
        ],
    )
    def test_forbidden_parts(self, relative: str, found: list[str]) -> None:
        """The module's own name and every folder above it are checked, whole words only."""
        assert names.forbidden_parts(relative, FORBIDDEN) == found

    def test_repo_has_none(self) -> None:
        """After the naming audit no module or package of the repo carries a forbidden name."""
        assert not names.module_name_issues(["config", "lib", "tools", "tests", "days"])

    def test_issue_line(self) -> None:
        """The issue names the file and the word."""
        issue = names.module_name_issue("tools/utils.py", "utils")
        assert issue.startswith("tools/utils.py:1 NAME001 module or package name 'utils'")


class TestSharedNames:
    """NAME002: the same public top-level function or class name in two modules of one namespace."""

    def test_public_definitions(self) -> None:
        """Top-level functions and classes, private ones left out, with their lines."""
        assert names.public_definitions(FIRST_SOURCE) == [(2, "load_answers"), (6, "DayReport"), (10, "main")]

    def test_duplicates_are_reported_in_both_modules(self) -> None:
        """Each copy names the other; entry-point names such as main are shared on purpose."""
        sources = {"tools/a.py": FIRST_SOURCE, "tools/b.py": SECOND_SOURCE}
        clashes = names.clashes(sources, NAMESPACES, SHARED)
        assert clashes == [
            names.Clash(path="tools/a.py", line=6, name="DayReport", other="tools/b.py"),
            names.Clash(path="tools/b.py", line=2, name="DayReport", other="tools/a.py"),
        ]

    def test_each_day_is_its_own_namespace(self) -> None:
        """A day may reuse a repo name and parse/test_* everywhere; two days never clash."""
        sources = {
            "tools/a.py": FIRST_SOURCE,
            "days/day01/solution/solve.py": DAY_SOURCE,
            "days/day02/solution/solve.py": DAY_SOURCE,
        }
        assert not names.clashes(sources, NAMESPACES, SHARED)

    def test_clash_inside_one_day(self) -> None:
        """Two modules of the same day defining one name do clash."""
        sources = {"days/day01/solution/solve.py": DAY_SOURCE, "days/day01/solution/io.py": DAY_SOURCE}
        found = {(clash.path, clash.name) for clash in names.clashes(sources, NAMESPACES, SHARED)}
        assert found == {
            ("days/day01/solution/solve.py", "load_answers"),
            ("days/day01/solution/io.py", "load_answers"),
        }

    def test_repo_has_none(self) -> None:
        """After the naming audit no two modules of the repo export one name."""
        assert not names.duplicate_name_issues()

    def test_issue_line(self) -> None:
        """The issue names both places."""
        issue = names.clash_issue(names.Clash(path="tools/a.py", line=6, name="DayReport", other="tools/b.py"))
        assert issue.startswith("tools/a.py:6 NAME002 DayReport is also defined in tools/b.py")
