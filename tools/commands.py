"""The project's own commands as argument lists for tools.process: one place spells each module path.

check_command runs aoc-check (tools.verify.check), quality_command aoc-lint (tools.lint.quality) and
day_tests_command aoc-test N and all_tests_command the whole aoc-test (tools.verify.testing), each with this
interpreter.
"""

from __future__ import annotations

from collections.abc import Iterable

from tools.runtime import python_executable


def _module_command(module: str, *arguments: str) -> list[str]:
    return [python_executable(), "-m", module, *arguments]


def check_command(days: Iterable[int], *flags: str) -> list[str]:
    """`aoc-check DAY... FLAGS` run with this interpreter."""
    return _module_command("tools.verify.check", *map(str, days), *flags)


def quality_command(paths: Iterable[str], *flags: str) -> list[str]:
    """`aoc-lint FLAGS PATH...` run with this interpreter."""
    return _module_command("tools.lint.quality", *flags, *paths)


def day_tests_command(day: int, *flags: str) -> list[str]:
    """`aoc-test DAY FLAGS` run with this interpreter."""
    return _module_command("tools.verify.testing", str(day), *flags)


def all_tests_command(*flags: str) -> list[str]:
    """The whole `aoc-test FLAGS` run with this interpreter."""
    return _module_command("tools.verify.testing", *flags)
