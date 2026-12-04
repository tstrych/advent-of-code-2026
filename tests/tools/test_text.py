"""tools/ text helpers: scrubbing, output capping, durations, transcripts and GitHub remotes.

One of settings().guard.fixture_paths: the GitHub remote URLs are written out plainly.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import project_root, settings
from tools.pipeline import metrics
from tools.publishing import agent_log, github, transcripts
from tools.verify import explore

pytestmark = pytest.mark.unit

PACKAGE_MARKER = "__init__.py"


class TestTextHelpers:
    """agent_log.scrub, explore.capped_output, metrics.format_elapsed, metrics.is_code."""

    def test_scrub_rewrites_machine_paths(self) -> None:
        """The project becomes `.`, the rest of home becomes `~`."""
        raw = f"read {project_root()}/days/day01 and {Path.home()}/notes"
        assert agent_log.scrub(raw) == "read ./days/day01 and ~/notes"

    def test_capped_output_keeps_short_text(self) -> None:
        """Short output is printed as is."""
        assert explore.capped_output("a\nb") == "a\nb"

    def test_capped_output_cuts_long_output(self) -> None:
        """Too many lines or characters are cut, with a note on the original size."""
        caps = settings().verify
        line_count = caps.explore_max_lines * 2
        many_lines = "\n".join(map(str, range(line_count)))
        kept = many_lines.splitlines()[: caps.explore_max_lines]
        assert explore.capped_output(many_lines).splitlines()[: caps.explore_max_lines] == kept
        assert f"({line_count} lines" in explore.capped_output(many_lines)
        one_long_line = explore.capped_output("x" * caps.explore_max_chars * 2)
        assert one_long_line.startswith("x" * caps.explore_max_chars)
        assert "\n... cut" in one_long_line

    def test_trailing_newline_is_not_a_cut(self) -> None:
        """Nothing was dropped, so no cut note."""
        assert "cut" not in explore.capped_output("a\nb\n")

    @pytest.mark.parametrize(
        ("seconds", "shown"),
        [(0.4, "0s"), (41.4, "41s"), (59.6, "1m 00s"), (125.0, "2m 05s"), (3600.0, "60m 00s")],
    )
    def test_format_duration(self, seconds: float, shown: str) -> None:
        """Seconds alone under a minute, then minutes and zero-padded seconds."""
        assert metrics.format_elapsed(seconds) == shown

    @pytest.mark.parametrize(
        ("filename", "source", "counted"),
        [
            (PACKAGE_MARKER, "", False),
            (PACKAGE_MARKER, '"""Day 01 solution package."""\n', False),
            (PACKAGE_MARKER, '"""Re-exports."""\n\nfrom math import gcd\n', True),
            ("solve.py", "", True),
        ],
    )
    def test_counted_modules(self, filename: str, source: str, *, counted: bool) -> None:
        """An `__init__.py` with nothing but a docstring is a package marker, not solution code."""
        assert metrics.is_code(filename, source) is counted


class TestPublishingText:
    """Transcript prompts, Claude Code's project key and GitHub remote URLs."""

    def test_command_noise_is_dropped(self) -> None:
        """Caveat blocks and <command-…> tags go; other tags and text stay."""
        raw = "<local-command-caveat>ignore</local-command-caveat><command-name>/day</command-name> 5 <b>"
        assert transcripts.without_command_noise(raw).split() == ["/day", "5", "<b>"]

    def test_project_key(self) -> None:
        """Claude Code's folder name: every non-alphanumeric character of the root becomes `-`."""
        key = transcripts.project_key()
        assert len(key) == len(str(project_root()))
        assert all(char == "-" or char.isalnum() for char in key)

    @pytest.mark.parametrize(
        ("remote", "repo"),
        [
            ("git@github.com:someone/aoc-2026.git", "someone/aoc-2026"),
            ("https://github.com/someone/aoc.py", "someone/aoc.py"),
        ],
    )
    def test_github_repo(self, remote: str, repo: str) -> None:
        """owner/name of a GitHub remote."""
        assert github.github_repo(remote) == repo

    @pytest.mark.parametrize("remote", ["https://gitlab.com/someone/aoc", "https://github.com/someone/aoc/extra"])
    def test_other_remotes_raise(self, remote: str) -> None:
        """Anything but a GitHub owner/name remote raises NotGitHubRemoteError naming the URL."""
        with pytest.raises(github.NotGitHubRemoteError, match=remote):
            github.github_repo(remote)
