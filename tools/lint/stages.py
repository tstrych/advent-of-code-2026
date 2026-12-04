"""The individual quality-gate stages; each returns its remaining issues as one-line strings.

Path stages check the given files; repo stages (architecture, dependencies) check the whole project.
Every tool runs with NO_COLOR set, so its output is plain text.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from enum import StrEnum

from config.settings import project_root
from tools.runtime import python_executable


class Marker(StrEnum):
    """Fixed command words and output fragments the stages rely on."""

    CHECK = "check"
    MYPY_NO_FILES = "There are no .py[i] files"
    PYTHON_LOCATION = ".py:"
    DEPTRY_PREFIX = "DEP"

    @classmethod
    def has_location(cls, line: str) -> bool:
        """`file.py:LINE` somewhere in the line."""
        after_locations = line.split(cls.PYTHON_LOCATION)[1:]
        return any(rest[:1].isdigit() for rest in after_locations)

    @classmethod
    def is_deptry_code(cls, word: str) -> bool:
        """A deptry rule code such as DEP001."""
        code = word.strip(":,()")
        digits = code.removeprefix(cls.DEPTRY_PREFIX)
        three_digits = len(digits) == len("001") and digits.isdigit()
        return code.startswith(cls.DEPTRY_PREFIX) and three_digits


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
    ruff.output(Marker.CHECK, "-q", "--fix", *paths)


def ruff_issues(paths: list[str]) -> list[str]:
    """PEP 8, validity, bug patterns, complexity, annotations, security patterns."""
    return Tool.named("ruff").issues(Marker.CHECK, "-q", "--output-format", "concise", *paths)


def mypy_issues(paths: list[str]) -> list[str]:
    """Type validity under --strict."""
    output = Tool(python_executable()).issues("-m", "mypy", "--no-error-summary", "--no-pretty", *paths)
    return [
        line for line in output if ": error:" in line or (": note:" not in line and Marker.MYPY_NO_FILES not in line)
    ]


def wemake_issues(paths: list[str]) -> list[str]:
    """Readability and design limits (names, density, members, methods, magic numbers)."""
    return Tool.named("flake8").issues(*paths)


def dead_code_issues(paths: list[str]) -> list[str]:
    """Unused code (vulture, >= 80% confidence) and unreachable code (pyscn control-flow analysis)."""
    unused = Tool.named("vulture").issues(*paths)
    unreachable = Tool.named("pyscn").issues(Marker.CHECK, "--select", "deadcode", *paths)
    return unused + [line for line in unreachable if Marker.has_location(line)]


def clone_issues(paths: list[str]) -> list[str]:
    """Duplicated code (pyscn clone detection, types 1-4)."""
    _, output = Tool.named("pyscn").output(Marker.CHECK, "--select", "clones", *paths)
    return [line for line in output.splitlines() if "clone of" in line]


def spelling_issues(paths: list[str]) -> list[str]:
    """Misspelled identifiers and words (typos)."""
    return Tool.named("typos").issues("--format", "brief", *paths)


def architecture_issues() -> list[str]:
    """Imports that cross the layers declared in tach.toml, and import cycles."""
    violations = Tool.named("tach").issues(Marker.CHECK)
    cycles = Tool.named("pyscn").issues(Marker.CHECK, "--select", "deps", "lib", "tools", "days")
    cycle_lines = [line for line in cycles if Marker.has_location(line) or "cycle" in line.lower()]
    return violations + cycle_lines


def dependency_issues() -> list[str]:
    """Imports of packages not declared in pyproject.toml (deptry)."""
    output = Tool.named("deptry").issues(".", "--no-ansi")
    return [line for line in output if any(Marker.is_deptry_code(word) for word in line.split())]
