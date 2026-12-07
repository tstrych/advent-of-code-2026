"""Regenerate the README's generated blocks (repository map, commands, diagrams) from the code; --check only compares.

usage: advent-of-code-readme [--check]
  Each block sits between its own pair of settings().readme markers and is rebuilt from what the repository is:
  map (the tracked folders and their docstrings or notes), commands (pyproject.toml's console scripts and their
  module docstrings) and diagrams (settings, tach.toml, the hook config, the workflows). Exit 1 when the README
  changed (the commit hook then stops so the new README is staged) or, with --check, when it is out of date.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping

from config.settings import project_root, settings
from tools.ops.readme.commands import commands_block
from tools.ops.readme.diagrams import diagrams_block
from tools.ops.readme.repo_map import repo_map_block
from tools.runtime import exit_with


class MissingMarkerError(ValueError):
    """The README lacks the start or end marker of a generated block."""


def generated_blocks() -> Mapping[str, Callable[[], str]]:
    """Block name -> what builds its body, in README order."""
    return {"map": repo_map_block, "commands": commands_block, "diagrams": diagrams_block}


def markers(block: str) -> tuple[str, str]:
    """The start and end marker lines of one block."""
    readme = settings().readme
    return readme.start_marker.format(block=block), readme.end_marker.format(block=block)


def replaced_block(readme: str, block: str, body: str) -> str:
    """The README with the text between `block`'s markers replaced by `body`."""
    start, end = markers(block)
    head, found_start, rest = readme.partition(start)
    _, found_end, tail = rest.partition(end)
    if not (found_start and found_end):
        raise MissingMarkerError(f"README needs the lines {start!r} and {end!r}")
    return f"{head}{start}\n{body}\n{end}{tail}"


def updated_readme(readme: str) -> str:
    """The README with every generated block rebuilt."""
    for block, build in generated_blocks().items():
        readme = replaced_block(readme, block, build())
    return readme


def main() -> None:
    """CLI entry point: regenerate (or with --check only compare) the README's blocks; exit 1 when they differ."""
    parser = argparse.ArgumentParser(prog="advent-of-code-readme", description=__doc__, allow_abbrev=False)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("--check", action="store_true", help="only report whether the README is up to date")
    check_only = parser.parse_args().check
    readme_path = project_root() / settings().readme.readme
    readme = readme_path.read_text()
    fresh = updated_readme(readme)
    if fresh == readme:
        exit_with(0)
    if not check_only:
        readme_path.write_text(fresh)
    verdict = "out of date, run advent-of-code-readme" if check_only else "regenerated"
    print(f"{settings().readme.readme}: generated blocks {verdict}")
    exit_with(1)


if __name__ == "__main__":
    main()
