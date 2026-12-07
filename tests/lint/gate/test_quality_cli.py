"""advent-of-code-lint's driver: which stages run on which paths, and the capped report it prints."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from config.settings import project_root
from tools.lint import quality, stages

GATED_FILE = "tools/lint/quality.py"
MISSING_FILE = "tools/no_such_module.py"
ISSUE_COUNT = 4
SHOWN = 2
HIDDEN = ISSUE_COUNT - SHOWN


class LintStoppedError(Exception):
    """advent-of-code-lint asked to stop; its exit status or failure message is the only argument."""


def stop_lint(reason: int | str) -> None:
    """Stand-in for tools.runtime.exit_with and fail: the reason travels up as LintStoppedError."""
    raise LintStoppedError(reason)


def path_stage(paths: list[str]) -> list[str]:
    """A path stage reporting one absolute location per path it was given."""
    return [f"{project_root()}/{path}:1 X001 checked" for path in paths]


def repo_stage() -> list[str]:
    """A repo stage with one finding."""
    return ["tach.toml:1 ARCH crossing"]


def linted(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[str, str]:
    """(how it stopped, what it printed) for `advent-of-code-lint ...arguments`; `clean` when it returned normally."""
    monkeypatch.setattr(quality, "exit_with", stop_lint)
    monkeypatch.setattr(quality, "fail", stop_lint)
    monkeypatch.setattr("sys.argv", ["advent-of-code-lint", *arguments])
    try:
        quality.main()
    except LintStoppedError as stopped:
        return str(stopped.args[0]), capsys.readouterr().out
    return "returned", capsys.readouterr().out


def missing_tool(_paths: list[str], **_options: bool) -> list[str]:
    """A collect_issues stand-in whose first tool is not installed."""
    raise FileNotFoundError("ruff not installed in the project env (uv sync --dev)")


def collecting(issues: list[str]) -> Callable[..., list[str]]:
    """A collect_issues stand-in answering these issues."""
    return lambda _paths, **_options: issues


@pytest.mark.component
def test_stages_see_only_existing_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing paths are dropped, fixes run first, and issue paths are printed repo-relative."""
    fixed: list[list[str]] = []
    monkeypatch.setattr(quality, "path_stages", lambda: {"fake": path_stage})
    monkeypatch.setattr(stages, "format_and_fix", fixed.append)
    issues = quality.collect_issues([GATED_FILE, MISSING_FILE], fix=True)
    assert fixed == [[GATED_FILE]]
    assert issues == [f"fake {GATED_FILE}:1 X001 checked"]


@pytest.mark.component
def test_repo_stages_only_for_whole_repo_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Repo-wide stages run only when asked; --no-fix leaves the files untouched."""
    monkeypatch.setattr(quality, "path_stages", dict)
    monkeypatch.setattr(quality, "repo_stages", lambda: {"arch": repo_stage})
    monkeypatch.setattr(stages, "format_and_fix", stop_lint)
    assert quality.collect_issues([GATED_FILE], fix=False) == []
    assert quality.collect_issues([GATED_FILE], fix=False, repo_wide=True) == ["arch tach.toml:1 ARCH crossing"]


@pytest.mark.functional
def test_clean_run_says_so(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """No issue left: one line, normal return."""
    monkeypatch.setattr(quality, "collect_issues", collecting([]))
    assert linted(monkeypatch, capsys, GATED_FILE) == ("returned", "quality: clean\n")


@pytest.mark.functional
def test_issues_are_capped(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """The count comes first, then at most --max issues and how to see the rest; the exit status is 1."""
    issues = [f"ruff x.py:{line} E1 bad" for line in range(ISSUE_COUNT)]
    monkeypatch.setattr(quality, "collect_issues", collecting(issues))
    how, printed = linted(monkeypatch, capsys, GATED_FILE, "--max", str(SHOWN))
    assert how == "1"
    assert printed.splitlines() == [
        f"quality: {ISSUE_COUNT} issue(s)",
        *issues[:SHOWN],
        f"... {HIDDEN} more (advent-of-code-lint --max {ISSUE_COUNT})",
    ]


@pytest.mark.functional
def test_missing_tool_fails_with_its_message(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A tool missing from the env stops the gate with the hint to sync the dev dependencies."""
    monkeypatch.setattr(quality, "collect_issues", missing_tool)
    how, _printed = linted(monkeypatch, capsys, GATED_FILE)
    assert "uv sync --dev" in how
