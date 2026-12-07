"""advent-of-code-remove deletes a day's solution or test files and refuses everything else, deleting nothing then."""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import repo_relative, settings
from tools.day_files import day_dir, day_tests_dir, solution_dir
from tools.ops import remove

DAY = 5
OTHER_DAY = 4
OTHER_DAY_FOLDER = "day04"
STUB = "buttons.py"


def planted(folder: Path, name: str) -> Path:
    """A module `name` in `folder`, created with its parents."""
    folder.mkdir(parents=True, exist_ok=True)
    module = folder / name
    module.write_text('"""Stub."""\n')
    return module


def removal_exit(_status: int) -> None:
    """Stands in for sys.exit inside fail() without ending the test process."""
    raise RemovalRefusedError


class RemovalRefusedError(Exception):
    """advent-of-code-remove stopped with an error."""


@pytest.mark.unit
@pytest.mark.usefixtures("scratch_days")
def test_only_solution_and_tests_are_removable() -> None:
    """Solution and test files are removable; output/, another day, a folder and a `..` escape are not."""
    stub = planted(solution_dir(DAY), STUB)
    test_module = planted(day_tests_dir(DAY), "test_stub.py")
    answers = planted(day_dir(DAY) / settings().paths.output_folder, "answers.py")
    other = planted(solution_dir(OTHER_DAY), STUB)
    solution = solution_dir(DAY)
    escape = solution / ".." / ".." / OTHER_DAY_FOLDER / solution.name / STUB
    assert remove.removable(DAY, stub.resolve())
    assert remove.removable(DAY, test_module.resolve())
    refused = [answers, other, solution, escape]
    assert not any(remove.removable(DAY, path.resolve()) for path in refused)


@pytest.mark.functional
@pytest.mark.usefixtures("scratch_days")
def test_cli_removes_and_reports(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """`advent-of-code-remove 5 <stub>` deletes the stub and prints what it removed."""
    stub = planted(solution_dir(DAY), STUB)
    monkeypatch.setattr("sys.argv", ["advent-of-code-remove", str(DAY), repo_relative(stub)])
    remove.main()
    assert not stub.exists()
    assert capsys.readouterr().out == f"removed {repo_relative(stub.resolve())}\n"


@pytest.mark.fuzz
@pytest.mark.usefixtures("scratch_days")
def test_one_refused_path_deletes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused path among good ones stops the run before any file is deleted."""
    stub = planted(solution_dir(DAY), STUB)
    other = planted(solution_dir(OTHER_DAY), STUB)
    monkeypatch.setattr("sys.argv", ["advent-of-code-remove", str(DAY), repo_relative(stub), repo_relative(other)])
    monkeypatch.setattr("sys.exit", removal_exit)
    with pytest.raises(RemovalRefusedError):
        remove.main()
    assert (stub.exists(), other.exists()) == (True, True)
