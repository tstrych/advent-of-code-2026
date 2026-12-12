"""The edit hook's view of an event: which paths were edited, what each one is, and the state kept between events."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from pydantic import ValidationError

from config.settings import project_root, settings
from tools.ops.hook_state import DayEdit, EditedFile, HookState, OtherEdit, RepoEdit, edited_paths, parsed_event

pytestmark = pytest.mark.unit

NOTEBOOK = "days/day04/solution/scratch.ipynb"


@pytest.fixture
def scratch_state(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """The hook state file moved into a scratch folder for one test."""
    state_file = project_scratch / "hook-state.json"
    monkeypatch.setenv("ADVENT_OF_CODE_PATHS__HOOK_STATE", str(state_file))
    settings.cache_clear()
    yield state_file
    settings.cache_clear()


def test_notebook_edits_name_their_path() -> None:
    """NotebookEdit's notebook_path counts as an edited file, like Edit's file_path."""
    event = parsed_event(f'{{"tool_name": "NotebookEdit", "tool_input": {{"notebook_path": "{NOTEBOOK}"}}}}')
    assert edited_paths(event) == (NOTEBOOK,)
    assert EditedFile(path=NOTEBOOK).classified() == DayEdit(path=NOTEBOOK, day=4)


def test_event_without_a_path_edits_nothing() -> None:
    """No tool_input, or one without a path, names no file."""
    assert not edited_paths({"tool_name": "Edit"})
    assert not edited_paths({"tool_input": {"command": "ls"}})


@pytest.mark.parametrize("name", settings().hook.repo_files)
def test_gate_configuration_is_a_repo_edit(name: str) -> None:
    """days/conftest.py, pyproject.toml, tach.toml, ... trigger the full repo gate, absolute paths included."""
    assert EditedFile(path=name).classified() == RepoEdit(path=name)
    absolute = f"{project_root()}/{name}"
    assert EditedFile(path=absolute).classified() == RepoEdit(path=absolute)


def test_code_outside_the_project_is_ignored() -> None:
    """A tools/*.py file in some other checkout does not trigger this repo's gate."""
    elsewhere = "/somewhere/else/tools/kinds.py"
    assert EditedFile(path=elsewhere).classified() == OtherEdit(path=elsewhere)


def test_other_files_are_ignored() -> None:
    """A README or a JSON file outside the days is nobody's concern."""
    assert EditedFile(path="README.md").classified() == OtherEdit(path="README.md")


def test_state_round_trip_and_validation(scratch_state: Path) -> None:
    """Tracked edits survive a reload; a malformed state file is refused, not half-read."""
    HookState().track(DayEdit(path="days/day02/solution/solve.py", day=2))
    HookState.load().track(RepoEdit(path=f"{project_root()}/tools/kinds.py"))
    assert HookState.load() == HookState(dirty_days=[2], dirty_files=["tools/kinds.py"], blocks=0)
    scratch_state.write_text('{"dirty_days": ["two"]}')
    with pytest.raises(ValidationError, match="dirty_days"):
        HookState.load()
