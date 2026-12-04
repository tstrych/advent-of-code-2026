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

from config.settings import project_root, settings
from tools.day_files import day_dir
from tools.ops.hook_checks import Check, failure_tails, failures, run_check
from tools.ops.hook_state import DayEdit, EditedFile, HookState, OtherEdit
from tools.ops.new_day import day_tests_dir
from tools.runtime import exit_with, python_executable, read_stdin, warn


def ruff_problems(path: str) -> list[str]:
    """Format + auto-fix the file silently; what ruff still reports (nothing when clean or ruff is missing)."""
    ruff = shutil.which("ruff")
    if not (ruff and path.endswith(".py")):
        return []
    timeout = settings().hook.ruff_timeout_s
    run_check([ruff, "format", "-q", path], timeout)
    run_check([ruff, "check", "-q", "--fix", path], timeout)
    exit_code, output = run_check([ruff, "check", "-q", "--output-format", "concise", path], timeout)
    relative_output = output.replace(f"{project_root()}/", "")[: settings().hook.ruff_report_chars]
    return [relative_output] if exit_code else []


def examples_check(day: int) -> Check:
    """The day's examples (aoc-check DAY --examples)."""
    command = [python_executable(), "-m", "tools.verify.check", str(day), "--examples"]
    return Check(command, settings().hook.examples_timeout_s, "")


def after_edit(event: dict[str, object]) -> int:
    """PostToolUse: lint the edited file; for a day file also run that day's examples."""
    edit = EditedFile.of(event).classified()
    if isinstance(edit, OtherEdit):
        return 0
    HookState.load().track(edit)
    examples = (examples_check(edit.day),) if isinstance(edit, DayEdit) else ()
    problems = [*ruff_problems(edit.path), *failures(examples)]
    report = "\n".join(problem for problem in problems if problem)
    if not report:
        return 0
    warn(report)
    return settings().hook.block_exit_code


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
    return failures(checks) + failure_tails(suites, hook.report_chars)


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
    return failure_tails(checks, hook.report_chars)


def before_stop() -> int:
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
    exit_with(after_edit(event) if parser.parse_args().stage == "post" else before_stop())


if __name__ == "__main__":
    main()
