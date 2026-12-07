"""advent-of-code-input-stats: an input described by its sizes, numbers and characters, never dumped."""

from __future__ import annotations

import string
from pathlib import Path

import pytest

from tools.verify import peek

GRID = "#.#\n.#.\n#.#\n"
BLOCKS = "1 2\n3\n\n40 -5\n"
WIDE_ALPHABET = f"{string.ascii_letters}\n"
FILE_NAME = "example1.txt"
DAY = 96


@pytest.mark.unit
def test_uniform_lines_hint_at_a_grid() -> None:
    """Equal line lengths are flagged as a likely grid; ragged lines are not."""
    assert peek.describe_lines(["abc", "def"]) == "line length: min 3 max 3  (uniform → grid?)"
    assert peek.describe_lines(["a", "abc"]) == "line length: min 1 max 3"


@pytest.mark.unit
def test_ints_report_count_range_and_densest_line() -> None:
    """Count, smallest, largest and the most integers found on one line."""
    described = peek.describe_ints([1, 2, -7, 30], ["1 2 -7", "30"])
    assert described == "ints: count 4, min -7, max 30, per line max 3"


@pytest.mark.unit
def test_few_chars_are_listed_with_counts() -> None:
    """A small charset is listed in order, with each character's count, newlines left out."""
    assert peek.describe_chars(GRID) == ["charset: #.", "char counts: {'#': 5, '.': 4}"]


@pytest.mark.unit
def test_many_distinct_chars_are_only_counted() -> None:
    """Past the listing limit only the charset size is shown, and no per-character counts."""
    assert peek.describe_chars(WIDE_ALPHABET) == [f"charset: {len(string.ascii_letters)} distinct"]


@pytest.mark.component
def test_blocks_and_numbers_are_summarised() -> None:
    """A two-block input reports its block sizes, its integers and its first and last line."""
    report = peek.describe_input(FILE_NAME, BLOCKS)
    assert report[0] == f"{FILE_NAME}: {len(BLOCKS)} chars, 4 lines, 2 blank-line blocks"
    assert "block sizes (lines): [2, 1]" in report
    assert "ints: count 5, min -5, max 40, per line max 2" in report
    assert report[-2:] == ["first line: 1 2", "last line:  40 -5"]


@pytest.mark.component
def test_text_without_numbers_has_no_int_line() -> None:
    """A grid of symbols in one block gets neither a block-size nor an ints line."""
    report = peek.describe_input(FILE_NAME, GRID)
    labels = {line.split(":")[0] for line in report}
    assert labels.isdisjoint({"ints", "block sizes (lines)"})


@pytest.mark.functional
def test_cli_prints_the_named_file(
    project_scratch: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`advent-of-code-input-stats DAY FILE` reads that file of the day's input folder and prints its description."""
    (project_scratch / FILE_NAME).write_text(GRID)
    monkeypatch.setattr(peek, "input_dir", lambda _day: project_scratch)
    monkeypatch.setattr("sys.argv", ["advent-of-code-input-stats", str(DAY), FILE_NAME])
    peek.main()
    printed = capsys.readouterr().out.splitlines()
    assert printed == peek.describe_input(FILE_NAME, GRID)
