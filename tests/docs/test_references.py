"""README.md and CLAUDE.md only name commands, paths, modules and headings that exist."""

from __future__ import annotations

import pytest

from tools.ops.readme import reference_kinds, references

NAMES = frozenset(("advent-of-code-check", "advent-of-code-lint"))
TOP_LEVEL = frozenset(("tools", "days", "config", "README.md"))


def broken_in(*lines: str) -> list[str]:
    """The broken references of a document made of `lines`, as `reference: problem`."""
    document = references.Document(name="DOC.md", lines=("# Start here", *lines))
    known = references.Known(names=NAMES, top_level=TOP_LEVEL)
    return [f"{broken.reference}: {broken.problem}" for broken in document.broken(known)]


@pytest.mark.unit
def test_command_words_skip_wildcards() -> None:
    """A full command name counts; the bare prefix and `advent-of-code-*` do not."""
    line = "run `uv run advent-of-code-check 4`, any advent-of-code-* tool or advent-of-code- alone"
    assert reference_kinds.command_words(line) == ["advent-of-code-check"]


@pytest.mark.unit
def test_placeholders_become_globs() -> None:
    """dayNN, NN and <name> match anything; a trailing slash is dropped."""
    assert reference_kinds.as_glob("days/dayNN/solution/test_<module>.py") == "days/day*/solution/test_*.py"
    assert reference_kinds.as_glob("tools/verify/") == "tools/verify"


@pytest.mark.unit
def test_ignore_query_keeps_a_folders_slash() -> None:
    """Git matches `days/*/input/` against a missing folder only when the query ends in a slash, as on CI."""
    assert reference_kinds.ignore_query("days/dayNN/input/") == "days/dayx/input/"
    assert reference_kinds.ignore_query("days/dayNN/input/input.txt") == "days/dayx/input/input.txt"


@pytest.mark.unit
def test_only_rooted_spans_are_paths() -> None:
    """A span is a path when its first part is a top-level entry; day-relative names and prose are not."""
    assert reference_kinds.looks_like_path("tools/verify/check.py", TOP_LEVEL)
    assert reference_kinds.looks_like_path("README.md", TOP_LEVEL)
    assert not reference_kinds.looks_like_path("output/PLAN.md", TOP_LEVEL)
    assert not reference_kinds.looks_like_path("tools and days", TOP_LEVEL)


@pytest.mark.unit
def test_heading_anchor_follows_github() -> None:
    """Lower case, punctuation dropped, spaces become hyphens."""
    assert (
        reference_kinds.heading_anchor(" Unattended use (`advent-of-code-nightly`)")
        == "unattended-use-advent-of-code-nightly"
    )


@pytest.mark.functional
def test_existing_references_pass() -> None:
    """Real commands, paths, placeholder paths, modules, anchors and files raise nothing."""
    assert not broken_in(
        "`uv run advent-of-code-check 4` and `tools/verify/check.py`",
        "a day: `days/dayNN/solution/solve.py`, ignored input `days/day01/input/input.txt`",
        "`tools.runtime.fail(message)` and `config.settings`",
        "[start](#start-here), [rules](CLAUDE.md), [site](https://adventofcode.com)",
    )


@pytest.mark.functional
def test_stale_references_are_named() -> None:
    """A renamed command, a moved file, a missing module, a dead anchor and a missing file are each reported."""
    assert broken_in(
        "`uv run advent-of-code-peek 4`",
        "`tools/verify/peek_old.py`",
        "`tools.nowhere.fail()`",
        "[gone](#no-such-heading) and [lost](LOST.md)",
    ) == [
        "advent-of-code-peek: no such command, hook or name",
        "tools/verify/peek_old.py: no such path",
        "tools.nowhere.fail(): no such module",
        "#no-such-heading: no such heading",
        "LOST.md: no such file",
    ]


@pytest.mark.regression
def test_docs_name_only_what_exists() -> None:
    """The committed README.md and CLAUDE.md: a rename or move that left them stale fails the gate."""
    stale = [str(broken) for broken in references.broken_references()]
    assert stale == []
