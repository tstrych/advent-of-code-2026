"""The individual quality-gate stages; each returns its remaining issues as one-line strings.

Path stages check the given files; repo stages (architecture, dependencies) check the whole project.
Every tool runs with NO_COLOR set, so its output is plain text.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass

from config.settings import project_root, settings
from tools.runtime import python_executable


def has_location(line: str) -> bool:
    """`file.py:LINE` somewhere in the line."""
    after_locations = line.split(settings().lint.python_location)[1:]
    return any(rest[:1].isdigit() for rest in after_locations)


def is_deptry_code(word: str) -> bool:
    """A deptry rule code such as DEP001."""
    lint = settings().lint
    code = word.strip(":,()")
    digits = code.removeprefix(lint.deptry_code_prefix)
    numbered = len(digits) == lint.deptry_code_digits and digits.isdigit()
    return code.startswith(lint.deptry_code_prefix) and numbered


@dataclass(frozen=True)
class Tool:
    """A command-line tool of the project env, run uncoloured in the project root."""

    executable: str

    @classmethod
    def named(cls, name: str) -> Tool:
        """The tool on PATH; FileNotFoundError when the dev dependencies are not synced."""
        found = shutil.which(name)
        if not found:
            raise FileNotFoundError(f"{name} not installed in the project env (uv sync --dev)")
        return cls(found)

    def output(self, *arguments: str) -> tuple[int, str]:
        """(exit code, stdout + stderr)."""
        environment = {**os.environ, "NO_COLOR": "1"}
        command = [self.executable, *arguments]
        completed = subprocess.run(
            command, cwd=project_root(), capture_output=True, text=True, check=False, env=environment
        )
        return completed.returncode, completed.stdout + completed.stderr

    def issues(self, *arguments: str) -> list[str]:
        """The non-blank output lines of a failed run ([] when the tool exits 0)."""
        exit_code, output = self.output(*arguments)
        if not exit_code:
            return []
        return [line for line in output.splitlines() if line.strip()]


def format_and_fix(paths: list[str]) -> None:
    """Silently apply ruff's formatter and safe fixes."""
    ruff = Tool.named("ruff")
    ruff.output("format", "-q", *paths)
    ruff.output(settings().lint.check_command, "-q", "--fix", *paths)


def ruff_issues(paths: list[str]) -> list[str]:
    """PEP 8, validity, bug patterns, complexity, annotations, security patterns."""
    check = settings().lint.check_command
    return Tool.named("ruff").issues(check, "-q", "--output-format", "concise", *paths)


def mypy_issues(paths: list[str]) -> list[str]:
    """Type validity under --strict."""
    output = Tool(python_executable()).issues("-m", "mypy", "--no-error-summary", "--no-pretty", *paths)
    no_files = settings().lint.mypy_no_files
    return [line for line in output if ": error:" in line or (": note:" not in line and no_files not in line)]


def wemake_issues(paths: list[str]) -> list[str]:
    """Readability and design limits (names, density, members, methods, magic numbers)."""
    return Tool.named("flake8").issues(*paths)


def dead_code_issues(paths: list[str]) -> list[str]:
    """Unused code (vulture, >= 80% confidence) and unreachable code (pyscn control-flow analysis)."""
    unused = Tool.named("vulture").issues(*paths)
    unreachable = Tool.named("pyscn").issues(settings().lint.check_command, "--select", "deadcode", *paths)
    return unused + [line for line in unreachable if has_location(line)]


def clone_issues(paths: list[str]) -> list[str]:
    """Duplicated code (pyscn clone detection, types 1-4)."""
    check = settings().lint.check_command
    _, output = Tool.named("pyscn").output(check, "--select", "clones", *paths)
    return [line for line in output.splitlines() if "clone of" in line]


def spelling_issues(paths: list[str]) -> list[str]:
    """Misspelled identifiers and words (typos)."""
    return Tool.named("typos").issues("--format", "brief", *paths)


def architecture_issues() -> list[str]:
    """Imports that cross the layers declared in tach.toml, and import cycles."""
    check = settings().lint.check_command
    violations = Tool.named("tach").issues(check)
    cycles = Tool.named("pyscn").issues(check, "--select", "deps", "lib", "tools", "days")
    cycle_lines = [line for line in cycles if has_location(line) or "cycle" in line.lower()]
    return violations + cycle_lines


def dependency_issues() -> list[str]:
    """Imports of packages not declared in pyproject.toml (deptry)."""
    output = Tool.named("deptry").issues(".", "--no-ansi")
    return [line for line in output if any(is_deptry_code(word) for word in line.split())]
