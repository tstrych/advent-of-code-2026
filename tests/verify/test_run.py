"""The runner (tools/verify/run.py) in process: one JSON line per run, diff or TODO part."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import settings
from tests.verify import toy_solution
from tools.runner.wire import DiffVerdict
from tools.verify import run

DAY = 96
EXAMPLE = "example1.txt"
TOY_TEXT = "1 2 3\n4\n5\n"
CASES = 7
PART_ONE = "1"
USES_TOY_DAY = pytest.mark.usefixtures("runner_toy_day")


@pytest.fixture
def runner_toy_day(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The runner imports tests/verify/toy_solution.py as the day's solution and reads inputs from scratch."""
    (project_scratch / EXAMPLE).write_text(TOY_TEXT)
    monkeypatch.setattr(run, "solution_module", lambda _day: toy_solution.__name__)
    monkeypatch.setattr(run, "input_dir", lambda _day: project_scratch)
    monkeypatch.setattr(run, "allow_deep_recursion", lambda _limit: None)
    return project_scratch


def run_line(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *arguments: str) -> object:
    """The JSON line `run.py DAY ...arguments` prints, decoded."""
    monkeypatch.setattr("sys.argv", ["run.py", str(DAY), *arguments])
    run.main()
    return json.loads(capsys.readouterr().out)


@pytest.mark.unit
def test_numbers_are_coerced_and_words_kept() -> None:
    """`1e3` becomes an int, `0.5` a float, anything non-numeric stays text."""
    kwargs = run._parse_kwargs(["steps=1e3", "rate=0.5", "name=a=b"])
    assert kwargs == {"steps": 1000, "rate": 0.5, "name": "a=b"}


@pytest.mark.unit
def test_mismatch_note_is_cut_to_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """The note names the case and both answers, and never exceeds settings().limits.note_max_chars."""
    monkeypatch.setenv("ADVENT_OF_CODE_LIMITS__NOTE_MAX_CHARS", "20")
    settings.cache_clear()
    note = run._mismatch_note(3, (PART_ONE, "2"), "x" * 100)
    settings.cache_clear()
    assert note == "case 3: fast=1 brute"


@pytest.mark.functional
@USES_TOY_DAY
def test_part_answer_and_seconds(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A part that answers prints its answer as text and a duration."""
    printed = run_line(monkeypatch, capsys, PART_ONE, EXAMPLE)
    assert isinstance(printed, dict)
    assert printed["ans"] == "15"
    assert printed["seconds"] >= 0


@pytest.mark.functional
@USES_TOY_DAY
def test_keyword_and_first_lines(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """--kw reaches the part as a keyword, --lines keeps only the first lines of the input."""
    printed = run_line(monkeypatch, capsys, PART_ONE, EXAMPLE, "--kw", "scale=10", "--lines", "1")
    assert isinstance(printed, dict)
    assert printed["ans"] == "60"


@pytest.mark.functional
@USES_TOY_DAY
def test_unimplemented_part_is_todo(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A part raising NotImplementedError prints {"todo": true}, not a crash."""
    assert run_line(monkeypatch, capsys, "2", EXAMPLE) == {"todo": True}


@pytest.mark.functional
@USES_TOY_DAY
def test_diff_agrees(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Fast and brute force agree on every generated case: the verdict carries the case count."""
    printed = run_line(monkeypatch, capsys, PART_ONE, "-", "--mode", "diff", "--cases", str(CASES))
    assert isinstance(printed, dict)
    assert printed["diff"] == DiffVerdict.AGREED
    assert printed["cases"] == CASES


@pytest.mark.functional
@USES_TOY_DAY
def test_diff_reports_first_mismatch(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A brute force that disagrees stops at case 0 with both answers and the input in the note."""
    monkeypatch.setattr(toy_solution, "brute1", lambda _puzzle: -1)
    printed = run_line(monkeypatch, capsys, PART_ONE, "-", "--mode", "diff")
    assert isinstance(printed, dict)
    assert printed["diff"] == DiffVerdict.MISMATCH
    assert str(printed["note"]).startswith("case 0: fast=")
    assert "brute=-1" in str(printed["note"])


@pytest.mark.functional
@USES_TOY_DAY
def test_diff_without_brute_force_is_todo(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Part 2 has no brute2: diff mode reports TODO instead of comparing."""
    assert run_line(monkeypatch, capsys, "2", "-", "--mode", "diff") == {"todo": True}
