"""The README's command list: every console script in pyproject.toml, grouped, with its module's own summary.

The summary is the first line of the entry point module's docstring, so renaming or re-describing a command changes
the README too. settings().readme.command_groups sorts them; a command in no group or a group naming an unknown
command raises UngroupedCommandError.
"""

from __future__ import annotations

import ast
import tomllib
from collections import Counter
from collections.abc import Mapping

from config.settings import project_root, settings

type Groups = Mapping[str, tuple[str, ...]]


class UngroupedCommandError(LookupError):
    """pyproject.toml's console scripts and settings().readme.command_groups disagree."""


def console_scripts() -> dict[str, str]:
    """Command name -> `module:function`, as pyproject.toml declares them."""
    source = project_root() / settings().readme.scripts_source
    return dict(tomllib.loads(source.read_text())["project"]["scripts"])


def module_summary(target: str) -> str:
    """First line of the docstring of the module `target` (`package.module:function`) points at."""
    module, _, _ = target.partition(":")
    source = project_root() / f"{module.replace('.', '/')}.py"
    docstring = ast.get_docstring(ast.parse(source.read_text()))
    if docstring is None:
        raise UngroupedCommandError(f"{source} needs a docstring: its first line describes the command")
    first_line, _, _ = docstring.partition("\n")
    return first_line


def checked_groups(scripts: Mapping[str, str], groups: Groups) -> None:
    """Raise UngroupedCommandError unless every script sits in exactly one group and every grouped name exists."""
    counted = Counter(name for group in groups.values() for name in group)
    missing = sorted(set(scripts) - set(counted))
    unknown = sorted(set(counted) - set(scripts))
    twice = sorted(name for name, seen in counted.items() if seen > 1)
    if missing or unknown or twice:
        problems = f"not grouped {missing}, unknown {unknown}, grouped twice {twice}"
        raise UngroupedCommandError(f"settings().readme.command_groups: {problems}")


def commands_block() -> str:
    """One Markdown table per group: `uv run <command>` and what it does."""
    scripts = console_scripts()
    groups = settings().readme.command_groups
    checked_groups(scripts, groups)
    sections = []
    for heading, names in groups.items():
        rows = (f"| `uv run {name}` | {module_summary(scripts[name])} |" for name in names)
        sections.append("\n".join((f"**{heading}**", "", "| Command | What it does |", "|---|---|", *rows)))
    return "\n\n".join(sections)
