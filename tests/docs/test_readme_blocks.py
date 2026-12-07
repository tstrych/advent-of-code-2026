"""advent-of-code-readme: each generated block is rebuilt between its markers and the gate fails when one is stale."""

from __future__ import annotations

import pytest

from config.settings import project_root, settings
from tools.ops.readme import blocks


@pytest.mark.unit
def test_markers_name_their_block() -> None:
    """Each block has its own start and end line, so blocks never overwrite each other."""
    start, end = blocks.markers("map")
    assert start.startswith("<!-- map:start")
    assert end == "<!-- map:end -->"


@pytest.mark.functional
def test_only_text_between_markers_changes() -> None:
    """Text before and after the markers is kept; what is between them is the new body."""
    start, end = blocks.markers("map")
    readme = f"intro\n{start}\nstale\n{end}\noutro\n"
    assert blocks.replaced_block(readme, "map", "fresh") == f"intro\n{start}\nfresh\n{end}\noutro\n"


@pytest.mark.fuzz
def test_readme_without_markers_is_refused() -> None:
    """Without both markers there is nowhere to write: an error naming the missing line."""
    start, _ = blocks.markers("commands")
    with pytest.raises(blocks.MissingMarkerError, match="commands:end"):
        blocks.replaced_block(f"{start}\nno end marker\n", "commands", "body")


@pytest.mark.regression
def test_readme_blocks_match_the_code() -> None:
    """The committed README is what advent-of-code-readme generates now: a stale block fails the gate everywhere."""
    readme = (project_root() / settings().readme.readme).read_text()
    assert blocks.updated_readme(readme) == readme, "README is stale: run uv run advent-of-code-readme"


class ReadmeExitedError(Exception):
    """Raised by the stand-in for exit_with, carrying the status."""


def readme_exit(status: int) -> None:
    """Stands in for exit_with without ending the test process."""
    raise ReadmeExitedError(status)


@pytest.mark.functional
def test_check_passes_on_a_current_readme(monkeypatch: pytest.MonkeyPatch) -> None:
    """advent-of-code-readme --check exits 0 when nothing would change."""
    monkeypatch.setattr("sys.argv", ["advent-of-code-readme", "--check"])
    monkeypatch.setattr(blocks, "exit_with", readme_exit)
    with pytest.raises(ReadmeExitedError, match="0"):
        blocks.main()
