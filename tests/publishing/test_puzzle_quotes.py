"""Puzzle text must not leak: committed day files never copy a long run of the day's private puzzle.md.

The repo check runs on this machine's real puzzles (skipped where none is present, as on CI); the planted cases
use an invented puzzle in a throwaway day and try to slip a quote past the guard by re-wrapping it.
"""

from __future__ import annotations

import pytest

from config.settings import project_root, settings
from lib.parsing import collapsed
from tests.conftest import DayReservations
from tests.tools.test_guard import scan_staged
from tools.day_files import input_files
from tools.process import run_in_root
from tools.publishing import quotes

pytestmark = pytest.mark.penetration

PLANTED_DAY = 97
INVENTED_PUZZLE = (
    "The lighthouse keeper counts the gulls on each of the seven rocks every morning, writes the numbers on the "
    "back of an old tide table, and on the last day of the month adds them up column by column to see which rock "
    "the gulls like best this season.\n\nHow many gulls sat on the busiest rock?\n"
)
PLAN = f"days/day{PLANTED_DAY}/output/PLAN.md"
NARROW = 40
WIDE = 60


def rewrapped(text: str, width: int) -> str:
    """The same words broken into lines of about `width` characters, as an editor would re-wrap them."""
    lines: list[str] = []
    for word in text.split():
        if lines and len(lines[-1]) + len(word) < width:
            lines[-1] = " ".join((lines[-1], word))
        else:
            lines.append(word)
    return "\n".join(lines)


def committed_day_files() -> list[str]:
    """Tracked files that may not quote their day's puzzle."""
    tracked = run_in_root(["git", "ls-files", settings().paths.days]).checked().splitlines()
    return [path for path in tracked if quotes.is_checked(path)]


def test_committed_files_quote_no_puzzle() -> None:
    """No plan, agent log, e-mail, test or solution shares a quote-length run with its puzzle.md."""
    checked = [path for path in committed_day_files() if quotes.puzzle_of(path).is_file()]
    if not checked:
        pytest.skip("no day's private puzzle.md is present here")
    leaking = [path for path in checked if quotes.copies_puzzle(path, (project_root() / path).read_text())]
    assert not leaking, f"puzzle text quoted in {leaking}: paraphrase those passages"


def test_rewrapped_quote_is_found() -> None:
    """Breaking the copied paragraph into new lines does not hide it."""
    document = f"# Plan\n\nThe story says:\n{rewrapped(INVENTED_PUZZLE, NARROW)}\n\nSo we sum columns.\n"
    assert quotes.quoted_passages(document, INVENTED_PUZZLE) == [collapsed(INVENTED_PUZZLE)]


def test_short_overlap_passes() -> None:
    """A phrase shorter than settings().guard.quote_chars (a name, a unit, a short rule) is not a quote."""
    phrase = collapsed(INVENTED_PUZZLE)[: settings().guard.quote_chars - 1]
    assert not quotes.quoted_passages(f"Paraphrase: {phrase} ...", INVENTED_PUZZLE)


def test_guard_blocks_a_quoting_plan(monkeypatch: pytest.MonkeyPatch, throwaway_day: DayReservations) -> None:
    """With the day's puzzle.md present, staging a plan that copies it is blocked; a paraphrase is not."""
    puzzle = input_files(throwaway_day(PLANTED_DAY)).puzzle
    puzzle.parent.mkdir(parents=True)
    puzzle.write_text(INVENTED_PUZZLE)
    quoting = {PLAN: f"# Plan\n\n{rewrapped(INVENTED_PUZZLE, WIDE)}\n"}
    assert scan_staged(monkeypatch, quoting, []) == [f"{PLAN} puzzle text quoted"]
    paraphrase = {PLAN: "# Plan\n\nSum the gull counts per rock and report the largest total.\n"}
    assert not scan_staged(monkeypatch, paraphrase, [])
