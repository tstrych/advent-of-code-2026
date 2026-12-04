"""Claude Code hooks. Silent on success; on failure one compact stderr message + exit 2 (fed back to Claude).

post  (PostToolUse Edit|Write|MultiEdit|NotebookEdit): ruff format + fix the edited .py file silently and report
      what ruff still finds; for a days/dayNN/* file also run that day's examples. Marks the day (or the repo
      file) dirty.
stop  (Stop): dirty days get the full check, the quality gate and, once days/dayNN/tests/ has test modules,
      `aoc-test N` (kinds, coverage, failures); dirty repo files (code under settings().hook.repo_code_dirs and
      the gate's configuration, settings().hook.repo_files) get exactly what prek runs: the whole-repo `aoc-lint`
      (tach included) and the whole `aoc-test` with its plugins. Blocks "done" up to settings().hook.max_blocks
      times, then lets go so Claude can report the failure honestly.
Edits made through Bash (sed, redirections, scripts) raise no PostToolUse edit event and cannot be seen here;
prek runs the same gate on every commit, which catches them.
Run as: uv run --project "$CLAUDE_PROJECT_DIR" "$CLAUDE_PROJECT_DIR"/.claude/hooks/aoc_hook.py post|stop
"""

from __future__ import annotations

import argparse
import shutil

from config.settings import project_root, settings
from tools.day_files import day_dir, day_tests_dir
from tools.ops.hook_checks import Check, failure_tails, failures, run_check
from tools.ops.hook_state import DayEdit, EditedFile, HookState, OtherEdit, edited_paths, parsed_event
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
    hook = settings().hook
    return Check(command, hook.examples_timeout_s, hook.examples_hint)


def edit_problems(path: str) -> list[str]:
    """Remember the edited day or repo file; what ruff and (for a day file) the day's examples still report."""
    edit = EditedFile(path).classified()
    if isinstance(edit, OtherEdit):
        return []
    HookState.load().track(edit)
    examples = (examples_check(edit.day),) if isinstance(edit, DayEdit) else ()
    return [*ruff_problems(edit.path), *failures(examples)]


def after_edit(stdin_text: str) -> int:
    """PostToolUse: lint each edited file; for a day file also run that day's examples."""
    problems = [problem for path in edited_paths(parsed_event(stdin_text)) for problem in edit_problems(path)]
    if not problems:
        return 0
    warn("\n".join(problems))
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


def repo_problems() -> list[str]:
    """What prek runs on a commit: the whole-repo quality gate (tach included) and the whole test suite."""
    hook = settings().hook
    python = python_executable()
    checks = (
        Check([python, "-m", "tools.lint.quality"], hook.quality_timeout_s, hook.quality_hint),
        Check([python, "-m", "tools.verify.testing"], hook.tests_timeout_s, hook.tests_hint),
    )
    return failure_tails(checks, hook.report_chars)


def before_stop() -> int:
    """Stop: block "done" while dirty days or repo files fail their checks (at most settings().hook.max_blocks)."""
    state = HookState.load()
    if not (state.dirty_days or state.dirty_files):
        return 0
    problems = day_problems(state.dirty_days) if state.dirty_days else []
    if state.dirty_files:
        problems.extend(repo_problems())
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
    exit_with(after_edit(read_stdin()) if parser.parse_args().stage == "post" else before_stop())


if __name__ == "__main__":
    main()
