"""The README's command list: pyproject.toml's console scripts, grouped, described by their own module docstrings."""

from __future__ import annotations

import pytest

from config.settings import settings
from tools.ops.readme import commands

SCRIPTS = frozendict({"first": "tools.a:main", "second": "tools.b:main"})


@pytest.mark.unit
def test_every_script_in_one_group_passes() -> None:
    """Two scripts, each grouped once: nothing to report."""
    commands.checked_groups(SCRIPTS, {"Solve": ("first",), "Check": ("second",)})


@pytest.mark.parametrize(
    ("groups", "problem"),
    [
        ({"Solve": ("first",)}, r"not grouped \['second'\]"),
        ({"Solve": ("first", "second", "third")}, r"unknown \['third'\]"),
        ({"Solve": ("first", "second"), "Check": ("second",)}, r"grouped twice \['second'\]"),
    ],
)
@pytest.mark.fuzz
def test_group_mismatch_is_refused(groups: dict[str, tuple[str, ...]], problem: str) -> None:
    """A new command nobody grouped, a stale name or a duplicate stops the README from being generated."""
    with pytest.raises(commands.UngroupedCommandError, match=problem):
        commands.checked_groups(SCRIPTS, groups)


@pytest.mark.functional
def test_summary_is_the_entry_module_docstring() -> None:
    """The check command is described by the first line of tools/verify/check.py's docstring."""
    target = commands.console_scripts()["advent-of-code-check"]
    assert commands.module_summary(target).startswith("The one verification command")


@pytest.mark.functional
def test_block_lists_every_command_once() -> None:
    """Every console script appears once, as `uv run <name>`, below its group's heading."""
    block = commands.commands_block()
    for heading in settings().readme.command_groups:
        assert f"**{heading}**" in block
    for name in commands.console_scripts():
        assert block.count(f"`uv run {name}`") == 1
