"""RET001: a retired abbreviation never comes back; the issue names the readable word that replaced it."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.lint.rules import retired

pytestmark = pytest.mark.unit

RETIRED = frozendict({"xyz": "extra-yield-zone"})
EXEMPT = ("docs/history.md", "days/*/output/**")


@pytest.mark.parametrize(
    "line",
    ["uv run xyz-check 3", "env XYZ_SESSION=1", "def xyz_time() -> int:", "the Xyz client", "run `xyz` now"],
)
def test_retired_word_is_found_in_any_spelling(line: str) -> None:
    """Command prefix, env prefix, identifier part, capitalised word and bare word all count."""
    assert retired.retired_word_lines(f"first\n{line}\n", RETIRED) == [(2, "xyz")]


@pytest.mark.parametrize("line", ["fetch from xyzzy.com", "the bxyz tool", "calls axyz_b", "x y z"])
def test_word_inside_another_word_is_not_found(line: str) -> None:
    """A letter or digit touching the word means it is part of another word."""
    assert not retired.retired_word_lines(line, RETIRED)


def test_issue_names_the_replacement() -> None:
    """The line says which word is retired and what to write instead."""
    issue = retired.retired_name_issue("tools/clock.py", 4, "xyz", RETIRED)
    assert issue == "tools/clock.py:4 RET001 'xyz' is a retired abbreviation; write 'extra-yield-zone'"


def test_exempt_paths_are_skipped() -> None:
    """History files keep what they recorded; everything else is checked."""
    tracked = ["docs/history.md", "days/day04/output/emails/run.md", "tools/clock.py"]
    assert retired.checked_paths(tracked, EXEMPT) == ["tools/clock.py"]


def test_tracked_files_are_scanned(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Every tracked text file outside the exempt paths is scanned; binary files and nested repositories are skipped."""
    root = tmp_path
    (root / "tools").mkdir()
    (root / "tools" / "clock.py").write_text("ok\nxyz_time = 1\n")
    (root / "docs").mkdir()
    (root / "docs" / "history.md").write_text("xyz forever\n")
    (root / "logo.png").write_bytes(b"\xff\xfe\x00xyz")
    (root / "worktree").mkdir()
    monkeypatch.setattr(retired, "project_root", lambda: root)
    monkeypatch.setattr(
        retired, "tracked_files", lambda: ["tools/clock.py", "docs/history.md", "logo.png", "worktree/"]
    )
    found = retired.retired_in_tracked_files(RETIRED, EXEMPT)
    assert found == ["tools/clock.py:2 RET001 'xyz' is a retired abbreviation; write 'extra-yield-zone'"]
