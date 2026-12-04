"""Claude Code hooks. Silent on success; on failure one compact stderr message + exit 2 (fed back to Claude).

post  (PostToolUse Edit|Write): ruff format + fix the edited .py file silently and report what ruff still finds;
      for a days/dayNN/* file also run that day's examples. Marks the day (or the repo file) dirty.
stop  (Stop): dirty days get the full check, the quality gate and, once days/dayNN/tests/ has test modules,
      `aoc-test N` (kinds, coverage, failures); dirty repo files (settings().hook.repo_code_dirs)
      get the gate, the declared architecture (tach) and the test suite. Blocks "done" up to
      settings().hook.max_blocks times, then lets go so Claude can report the failure honestly.
Run as: uv run --project "$CLAUDE_PROJECT_DIR" "$CLAUDE_PROJECT_DIR"/.claude/hooks/aoc_hook.py post|stop
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from typing import NamedTuple

from config.settings import project_root, settings
from tools.common import day_dir
from tools.ops.hook_state import EditedFile, HookState
from tools.ops.new_day import day_tests_dir
from tools.runtime import python_executable, read_stdin, warn


class Check(NamedTuple):
    """One command the hook runs, its time limit, and the hint shown to Claude when it fails."""

    command: list[str]
    timeout_s: float
    hint: str


def run(command: list[str], timeout: float) -> tuple[int, str]:
    """Run in the project root; return (exit code, combined output)."""
    try:
        completed = subprocess.run(
            command, cwd=project_root(), capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return 1, " ".join([*command[1:3], "hook timeout"])
    return completed.returncode, (completed.stdout + completed.stderr).strip()


def ruff_report(edited: EditedFile) -> str:
    """Format + auto-fix the file silently; return what ruff still reports ("" if clean or no ruff)."""
    ruff = shutil.which("ruff")
    if not ruff:
        return ""
    timeout = settings().hook.ruff_timeout_s
    run([ruff, "format", "-q", edited.path], timeout)
    run([ruff, "check", "-q", "--fix", edited.path], timeout)
    exit_code, output = run([ruff, "check", "-q", "--output-format", "concise", edited.path], timeout)
    relative_output = output.replace(f"{project_root()}/", "")
    return relative_output[: settings().hook.ruff_report_chars] if exit_code else ""


def failures(checks: tuple[Check, ...], keep_chars: int) -> list[str]:
    """Run each (command, timeout, hint); for each failure its output tail (`keep_chars`, 0 = all) and its hint."""
    problems: list[str] = []
    for check in checks:
        exit_code, output = run(check.command, check.timeout_s)
        if exit_code:
            problems.extend((output[-keep_chars:] if keep_chars else output, check.hint))
    return problems


def post(event: dict[str, object]) -> int:
    """PostToolUse: lint the edited file; for a day file also run that day's examples."""
    edited = EditedFile.of(event)
    days = edited.day_numbers()
    if not (days or edited.is_repo_code()):
        return 0
    HookState.load().track(edited)
    hook = settings().hook
    examples = tuple(
        Check([python_executable(), "-m", "tools.verify.check", str(day), "--examples"], hook.examples_timeout_s, "")
        for day in days
    )
    ruff_problem = ruff_report(edited) if edited.path.endswith(".py") else ""
    report = "\n".join(problem for problem in (ruff_problem, *failures(examples, 0)) if problem)
    if not report:
        return 0
    warn(report)
    return hook.block_exit_code


def has_day_tests(day: int) -> bool:
    """The day's tests/ folder holds at least one test module."""
    return any(day_tests_dir(day).glob(settings().testing.day_test_files))


def day_problems(days: list[int]) -> list[str]:
    """Failures of the full check, the quality gate and (once written) the day's tests, for these days."""
    hook = settings().hook
    python = python_executable()
    day_paths = [str(day_dir(day)) for day in days]
    checks = (
        Check([python, "-m", "tools.verify.check", *map(str, days)], hook.check_timeout_s, hook.slow_hint),
        Check([python, "-m", "tools.lint.quality", *day_paths], hook.quality_timeout_s, hook.quality_hint),
    )
    suites = tuple(
        Check([python, "-m", "tools.verify.testing", str(day)], hook.tests_timeout_s, hook.day_tests_hint)
        for day in days
        if has_day_tests(day)
    )
    return failures(checks, 0) + failures(suites, hook.report_chars)


def quality_gate(files: list[str]) -> Check:
    """The quality gate on the edited repo files that still exist; the whole-repo gate when all were deleted."""
    hook = settings().hook
    existing = [path for path in files if (project_root() / path).exists()]
    command = [python_executable(), "-m", "tools.lint.quality", *existing]
    return Check(command, hook.quality_timeout_s, hook.quality_hint)


def repo_problems(files: list[str]) -> list[str]:
    """Quality gate on edited repo files, the declared architecture (tach.toml), and the test suite."""
    hook = settings().hook
    python = python_executable()
    checks = (
        quality_gate(files),
        Check([python, "-m", "tach", "check"], hook.tach_timeout_s, hook.architecture_hint),
        Check(
            [python, "-m", "pytest", "-p", settings().testing.report_plugin, "-q", "-x", "tests"],
            hook.tests_timeout_s,
            hook.tests_hint,
        ),
    )
    return failures(checks, hook.report_chars)


def stop() -> int:
    """Stop: block "done" while dirty days or repo files fail their checks (at most settings().hook.max_blocks)."""
    state = HookState.load()
    if not (state.dirty_days or state.dirty_files):
        return 0
    problems = day_problems(state.dirty_days) if state.dirty_days else []
    if state.dirty_files:
        problems.extend(repo_problems(state.dirty_files))
    state.blocks += 1
    max_blocks = settings().hook.max_blocks
    if not problems or state.blocks > max_blocks:
        HookState().save()
        return 0
    state.save()
    warn(f"Not done — check/quality failed (attempt {state.blocks}/{max_blocks}):")
    warn("\n".join(problems))
    return settings().hook.block_exit_code


def main() -> None:
    """Dispatch `post` (with the hook event JSON from stdin) or `stop`, exiting with the hook's code."""
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("post", "stop"))
    event: dict[str, object] = json.loads(read_stdin() or "{}")
    parser.exit(post(event) if parser.parse_args().stage == "post" else stop())


if __name__ == "__main__":
    main()
