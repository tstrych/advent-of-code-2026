"""The README's repository map: folders from git, each explained by its package docstring or a note."""

from __future__ import annotations

import pytest

from config.settings import settings
from tools.ops.readme import repo_map

TRACKED = (
    "README.md",
    "lib/grid.py",
    "tools/verify/check.py",
    "tools/lint/quality.py",
    ".github/workflows/gate.yml",
    "days/day01/solution/solve.py",
    "lib/deep/inner/module.py",
)


@pytest.mark.unit
def test_top_level_then_expanded_children() -> None:
    """Only expanded folders show their subfolders; dot folders come last; loose files are no folders."""
    folders = repo_map.tracked_folders(TRACKED, ("tools", ".github"))
    assert folders == ["days", "lib", "tools", "tools/lint", "tools/verify", ".github", ".github/workflows"]


@pytest.mark.functional
def test_package_folder_uses_its_docstring() -> None:
    """lib/ is a package, so its line is the first line of lib/__init__.py's docstring."""
    assert repo_map.folder_summary("lib").startswith("Helpers shared by every day")


@pytest.mark.functional
def test_plain_folder_uses_its_note() -> None:
    """docs/ is no package, so its line comes from settings().readme.folder_notes."""
    assert repo_map.folder_summary("docs") == settings().readme.folder_notes["docs"]


@pytest.mark.fuzz
def test_unexplained_folder_is_refused() -> None:
    """A new folder nobody explained stops the README from being generated, naming the folder."""
    with pytest.raises(repo_map.MissingNoteError, match="unexplained/"):
        repo_map.folder_summary("unexplained")


@pytest.mark.functional
def test_day_parts_follow_the_days_folder() -> None:
    """Right after days/ come the generic day and its input, solution, tests and output folders."""
    paths = [path for path, _ in repo_map.map_rows(TRACKED)]
    days_at = paths.index("days/")
    after_days = paths[days_at + 1 : days_at + 3]
    assert after_days == ["days/dayNN/", "days/dayNN/input/"]
    assert "README.md" in paths


@pytest.mark.unit
def test_table_cell_escapes_pipes() -> None:
    """A pipe in a purpose would split the Markdown table row."""
    assert repo_map.table_cell("input|puzzle") == r"input\|puzzle"
