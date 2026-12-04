"""Claude Code hooks. Silent on success; on failure one compact stderr message + exit 2 (fed back to Claude).

post  (PostToolUse Edit|Write): ruff format + fix the edited .py file silently and report what ruff still finds;
      for a days/dayNN/* file also run that day's examples. Marks the day (or the repo file) dirty.
stop  (Stop): dirty days get the full check and the quality gate; dirty repo files (settings().hook.repo_code_dirs)
      get the gate, the declared architecture (tach) and the test suite. Blocks "done" up to
      settings().hook.max_blocks times, then lets go so Claude can report the failure honestly.
Run as: uv run --project "$CLAUDE_PROJECT_DIR" "$CLAUDE_PROJECT_DIR"/.claude/hooks/aoc_hook.py post|stop
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from config.settings import project_root, settings
from tools.common import day_dir
from tools.runtime import python_executable, read_stdin, warn

type Check = tuple[list[str], float, str]


@dataclass
class HookState:
    """Days edited since the last clean Stop, and how often Stop was blocked for them."""

    dirty: list[int] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    blocks: int = 0

    @classmethod
    def path(cls) -> Path:
        """Where the hook remembers dirty days and files between events (settings().paths.hook_state)."""
        return project_root() / settings().paths.hook_state

    @classmethod
    def load(cls) -> HookState:
        """Read the state file (fresh state if missing)."""
        if not cls.path().exists():
            return cls()
        stored = json.loads(cls.path().read_text())
        dirty_days = [int(day) for day in stored["dirty"]]
        dirty_files = [str(path) for path in stored.get("files", [])]
        return cls(dirty=dirty_days, files=dirty_files, blocks=int(stored["blocks"]))

    def save(self) -> None:
        """Write the state file."""
        snapshot = {"dirty": self.dirty, "files": self.files, "blocks": self.blocks}
        self.path().write_text(json.dumps(snapshot))

    def track(self, edited: EditedFile) -> None:
        """Remember an edited day / repo file until the next clean Stop, and save."""
        days = edited.day_numbers()
        if days:
            self.dirty = sorted({*self.dirty, *days})
        else:
            root = project_root()
            self.files = sorted({*self.files, edited.path.removeprefix(f"{root}/")})
        self.save()


@dataclass(frozen=True)
class EditedFile:
    """The file an Edit/Write tool call touched, as given by Claude Code (absolute or repo-relative)."""

    path: str

    @classmethod
    def of(cls, event: dict[str, object]) -> EditedFile:
        """The file_path of the tool call ("" if none)."""
        tool_input = event.get("tool_input")
        return cls(str(tool_input.get("file_path", "")) if isinstance(tool_input, dict) else "")

    def day_numbers(self) -> list[int]:
        """[NN] for a file inside a days/dayNN/ folder, [] otherwise."""
        days_folder = settings().paths.days
        _, found, rest = self.path.partition(f"{days_folder}/day")
        digits, separator = rest[:2], rest[2:3]
        is_day = len(digits) == len("NN") and digits.isdecimal() and separator == "/"
        return [int(digits)] if found and is_day else []

    def is_repo_code(self) -> bool:
        """A .py file under one of settings().hook.repo_code_dirs."""
        anchored = f"/{self.path}"
        in_code_dir = any(f"/{folder}/" in anchored for folder in settings().hook.repo_code_dirs)
        return in_code_dir and self.path.endswith(".py")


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
    for command, timeout, hint in checks:
        exit_code, output = run(command, timeout)
        if exit_code:
            problems.extend((output[-keep_chars:] if keep_chars else output, hint))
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
        ([python_executable(), "-m", "tools.verify.check", str(day), "--examples"], hook.examples_timeout_s, "")
        for day in days
    )
    ruff_problem = ruff_report(edited) if edited.path.endswith(".py") else ""
    report = "\n".join(problem for problem in (ruff_problem, *failures(examples, 0)) if problem)
    if not report:
        return 0
    warn(report)
    return hook.block_exit_code


def day_problems(days: list[int]) -> list[str]:
    """Failures of the full check and the quality gate for these days (empty when both are clean)."""
    hook = settings().hook
    python = python_executable()
    day_paths = [str(day_dir(day)) for day in days]
    checks = (
        ([python, "-m", "tools.verify.check", *map(str, days)], hook.check_timeout_s, hook.slow_hint),
        ([python, "-m", "tools.lint.quality", *day_paths], hook.quality_timeout_s, hook.quality_hint),
    )
    return failures(checks, 0)


def repo_problems(files: list[str]) -> list[str]:
    """Quality gate on edited repo files, the declared architecture (tach.toml), and the test suite."""
    hook = settings().hook
    python = python_executable()
    existing = [path for path in files if (project_root() / path).exists()] or ["tools"]
    checks = (
        ([python, "-m", "tools.lint.quality", *existing], hook.quality_timeout_s, hook.quality_hint),
        ([python, "-m", "tach", "check"], hook.ruff_timeout_s, hook.architecture_hint),
        ([python, "-m", "pytest", "-q", "-x", "tests"], hook.tests_timeout_s, hook.tests_hint),
    )
    return failures(checks, hook.report_chars)


def stop() -> int:
    """Stop: block "done" while dirty days or repo files fail their checks (at most settings().hook.max_blocks)."""
    state = HookState.load()
    if not (state.dirty or state.files):
        return 0
    problems = day_problems(state.dirty) if state.dirty else []
    if state.files:
        problems.extend(repo_problems(state.files))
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
