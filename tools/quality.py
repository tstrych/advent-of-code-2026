"""Code-quality gate: format and auto-fix silently, then report only what is left.

usage: aoc-lint [PATH ...] [--no-fix] [--max N]
  default PATH: lib tools .claude/hooks days

Stages, all must be clean:
  1. ruff format            PEP 8 layout, auto-applied
  2. ruff check --fix       PEP 8, validity, bug patterns, complexity
  3. mypy --strict          type validity
  4. flake8 (wemake, WPS)   readability and design rules
  5. no comments            code explains itself; `#` comments, noqa and type-ignore are rejected
Prints `quality: clean` or one line per issue, capped, and exits 1 when not clean.
The issue cap keeps the output short enough to act on without flooding the model's context.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tokenize
from pathlib import Path

from tools.common import ROOT

DEFAULT_PATHS = ("lib", "tools", ".claude/hooks", "days")
DEFAULT_MAX_ISSUES = 15
ROOT_PREFIX = f"{ROOT}/"
SKIPPED_DIRS = frozenset((".venv", "__pycache__"))
NO_FILES = "There are no .py[i] files"
COMMENT_PREVIEW = 60


def _run(cmd: list[str]) -> list[str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    output = (proc.stdout + proc.stderr).splitlines() if proc.returncode else []
    return [line for line in output if line.strip()]


def _mypy_lines(paths: list[str]) -> list[str]:
    output = _run([sys.executable, "-m", "mypy", "--no-error-summary", "--no-pretty", *paths])
    return [line for line in output if ": error:" in line or (": note:" not in line and NO_FILES not in line)]


def _tool(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        sys.exit(f"{name} not installed in the project env (uv sync --dev)")
    return found


def _python_files(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = ROOT / raw
        if path.is_file() and path.suffix == ".py":
            found.append(path)
        elif path.is_dir():
            found.extend(
                candidate
                for candidate in sorted(path.rglob("*.py"))
                if SKIPPED_DIRS.isdisjoint(candidate.relative_to(ROOT).parts)
            )
    return found


def _file_comments(path: Path) -> list[str]:
    with path.open("rb") as source:
        tokens = list(tokenize.tokenize(source.readline))
    comments = [token for token in tokens if token.type == tokenize.COMMENT]
    return [_comment_issue(path, token) for token in comments]


def _comment_issue(path: Path, token: tokenize.TokenInfo) -> str:
    line_number = token.start[0]
    return f"{path}:{line_number} CMT comment not allowed: {token.string[:COMMENT_PREVIEW]}"


def _comment_lines(paths: list[str]) -> list[str]:
    return [issue for path in _python_files(paths) for issue in _file_comments(path)]


def collect_issues(paths: list[str], *, fix: bool) -> list[str]:
    """Run every stage and return remaining issues as `path:line CODE message` lines."""
    ruff = _tool("ruff")
    if fix:
        _run([ruff, "format", "-q", *paths])
        _run([ruff, "check", "-q", "--fix", *paths])
    ruff_check = [ruff, "check", "-q", "--output-format", "concise", *paths]
    issues = [f"ruff {line}" for line in _run(ruff_check)]
    issues += [f"mypy {line}" for line in _mypy_lines(paths)]
    issues += [f"wps  {line}" for line in _run([_tool("flake8"), *paths])]
    issues += [f"cmt  {line}" for line in _comment_lines(paths)]
    return [issue.replace(ROOT_PREFIX, "") for issue in issues]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", default=list(DEFAULT_PATHS))
    parser.add_argument("--no-fix", action="store_true")
    parser.add_argument("--max", type=int, default=DEFAULT_MAX_ISSUES, help="max issues printed")
    args = parser.parse_args()

    issues = collect_issues(args.paths, fix=not args.no_fix)
    if not issues:
        print("quality: clean")
        return
    print(f"quality: {len(issues)} issue(s)")
    print("\n".join(issues[: args.max]))
    if len(issues) > args.max:
        print(f"... {len(issues) - args.max} more (aoc-lint --max {len(issues)})")
    sys.exit(1)


if __name__ == "__main__":
    main()
