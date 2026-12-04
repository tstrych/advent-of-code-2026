"""The individual quality-gate stages; each returns its remaining issues as one-line strings.

Path stages check the given files; repo stages (architecture, dependencies) check the whole project.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys

from tools.common import ROOT

MYPY_NO_FILES = "There are no .py[i] files"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
PYSCN_FINDING = re.compile(r"\.py:\d+")
DEPTRY_FINDING = re.compile(r"\bDEP\d{3}\b")
CHECK = "check"


def _run(command: list[str]) -> list[str]:
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    output = (completed.stdout + completed.stderr).splitlines() if completed.returncode else []
    return [ANSI.sub("", line) for line in output if line.strip()]


def _tool(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        sys.exit(f"{name} not installed in the project env (uv sync --dev)")
    return found


def format_and_fix(paths: list[str]) -> None:
    """Silently apply ruff's formatter and safe fixes."""
    ruff = _tool("ruff")
    _run([ruff, "format", "-q", *paths])
    _run([ruff, CHECK, "-q", "--fix", *paths])


def ruff_issues(paths: list[str]) -> list[str]:
    """PEP 8, validity, bug patterns, complexity, annotations, security patterns."""
    return _run([_tool("ruff"), CHECK, "-q", "--output-format", "concise", *paths])


def mypy_issues(paths: list[str]) -> list[str]:
    """Type validity under --strict."""
    output = _run([sys.executable, "-m", "mypy", "--no-error-summary", "--no-pretty", *paths])
    return [line for line in output if ": error:" in line or (": note:" not in line and MYPY_NO_FILES not in line)]


def wemake_issues(paths: list[str]) -> list[str]:
    """Readability and design limits (names, density, members, methods, magic numbers)."""
    return _run([_tool("flake8"), *paths])


def dead_code_issues(paths: list[str]) -> list[str]:
    """Unused code (vulture, >= 80% confidence) and unreachable code (pyscn control-flow analysis)."""
    unused = _run([_tool("vulture"), *paths])
    unreachable = _run([_tool("pyscn"), CHECK, "--select", "deadcode", *paths])
    return unused + [line for line in unreachable if PYSCN_FINDING.search(line)]


def clone_issues(paths: list[str]) -> list[str]:
    """Duplicated code (pyscn clone detection, types 1-4)."""
    command = [_tool("pyscn"), CHECK, "--select", "clones", *paths]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    output = ANSI.sub("", completed.stdout + completed.stderr)
    return [line for line in output.splitlines() if "clone of" in line]


def spelling_issues(paths: list[str]) -> list[str]:
    """Misspelled identifiers and words (typos)."""
    return _run([_tool("typos"), "--format", "brief", *paths])


def architecture_issues() -> list[str]:
    """Imports that cross the layers declared in tach.toml, and import cycles."""
    violations = _run([_tool("tach"), CHECK])
    cycles = _run([_tool("pyscn"), CHECK, "--select", "deps", "lib", "tools", "days"])
    cycle_lines = [line for line in cycles if PYSCN_FINDING.search(line) or "cycle" in line.lower()]
    return violations + cycle_lines


def dependency_issues() -> list[str]:
    """Imports of packages not declared in pyproject.toml (deptry)."""
    return [line for line in _run([_tool("deptry"), ".", "--no-ansi"]) if DEPTRY_FINDING.search(line)]
