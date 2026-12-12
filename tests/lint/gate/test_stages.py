"""The gate's tool stages: how each tool's output becomes issue lines (the tools answered by a script)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from pydantic import Field

from lib.records import MutableRecord
from tools.lint import stages
from tools.process import Completed

CHECKED = "x.py"
LOCATED = "x.py:3: unused import 'os'"
SUMMARY = "Found 1 issue"
CLEAN = Completed(command=("tool",), status=0, stdout="all good\n", stderr="")


def tool_failure(*output_lines: str) -> Completed:
    """A tool run that exited 1 printing these lines."""
    return Completed(command=("tool",), status=1, stdout="\n".join(output_lines), stderr="")


class ScriptedTools(MutableRecord):
    """Stand-in for run_in_root: each tool (or python -m module) answers with its scripted run."""

    answers: Mapping[str, Completed]
    commands: list[list[str]] = Field(default_factory=list)

    def __call__(self, command: Sequence[str]) -> Completed:
        """Record the command and answer for its tool."""
        self.commands.append(list(command))
        name = Path(command[0]).name
        tool = command[2] if name.startswith("python") else name
        return self.answers.get(tool, CLEAN)


def scripted_tools(monkeypatch: pytest.MonkeyPatch, **answers: Completed) -> ScriptedTools:
    """The stages run their tools through ScriptedTools with these answers (others exit 0)."""
    tools = ScriptedTools(answers=answers)
    monkeypatch.setattr(stages, "run_in_root", tools)
    return tools


@pytest.mark.unit
def test_locations_and_deptry_codes() -> None:
    """`file.py:LINE` counts as a location, `file.py:` alone does not; DEP + three digits is a deptry code."""
    assert stages.has_location(LOCATED)
    assert not stages.has_location("x.py: no line")
    assert stages.is_deptry_code("(DEP001)")
    assert not stages.is_deptry_code("DEP01")
    assert not stages.is_deptry_code("XDEP001")


@pytest.mark.unit
def test_missing_tool_names_itself() -> None:
    """A tool not on PATH is a FileNotFoundError that says how to install the dev dependencies."""
    with pytest.raises(FileNotFoundError, match="no-such-linter not installed"):
        stages.Tool.named("no-such-linter")


@pytest.mark.component
def test_passing_tools_report_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whatever a tool prints, exit 0 means no issue."""
    scripted_tools(monkeypatch)
    assert stages.ruff_issues([CHECKED]) == []
    assert stages.wemake_issues([CHECKED]) == []
    assert stages.spelling_issues([CHECKED]) == []


@pytest.mark.component
def test_fixes_format_then_check(monkeypatch: pytest.MonkeyPatch) -> None:
    """format_and_fix runs ruff format and then ruff check --fix on the paths."""
    tools = scripted_tools(monkeypatch)
    stages.format_and_fix([CHECKED])
    arguments = [command[1:] for command in tools.commands]
    assert arguments == [["format", "-q", CHECKED], ["check", "-q", "--fix", CHECKED]]


@pytest.mark.component
def test_mypy_keeps_errors_not_notes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Errors stay; notes and the no-files message are dropped."""
    error = "x.py:1: error: bad type  [arg-type]"
    scripted_tools(monkeypatch, mypy=tool_failure(error, "x.py:1: note: see here", "There are no .py[i] files in x"))
    assert stages.mypy_issues([CHECKED]) == [error]


@pytest.mark.component
def test_dead_code_keeps_located_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every vulture line counts; pyscn's lines only with a location."""
    scripted_tools(monkeypatch, vulture=tool_failure(LOCATED), pyscn=tool_failure("x.py:9: unreachable", SUMMARY))
    assert stages.dead_code_issues([CHECKED]) == [LOCATED, "x.py:9: unreachable"]


@pytest.mark.component
def test_clones_are_read_from_any_exit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pyscn's `clone of` lines are issues even when it exits 0."""
    clone = "x.py:4 clone of y.py:8"
    scripted_tools(
        monkeypatch,
        pyscn=Completed(
            command=("pyscn",),
            status=0,
            stdout=f"{clone}\n{SUMMARY}\n",
            stderr="",
        ),
    )
    assert stages.clone_issues([CHECKED]) == [clone]


@pytest.mark.component
def test_architecture_joins_layers_and_cycles(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tach's violations, then pyscn's located or cycle lines."""
    crossing = "tools/a.py:2 imports days"
    scripted_tools(monkeypatch, tach=tool_failure(crossing), pyscn=tool_failure("Import cycle: a -> b -> a", SUMMARY))
    assert stages.architecture_issues() == [crossing, "Import cycle: a -> b -> a"]


@pytest.mark.component
def test_dependencies_keep_deptry_findings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only lines carrying a deptry code are issues."""
    finding = "tools/a.py:1:0: DEP001 'leftpad' imported but missing"
    scripted_tools(monkeypatch, deptry=tool_failure("Scanning 120 files...", finding))
    assert stages.dependency_issues() == [finding]
