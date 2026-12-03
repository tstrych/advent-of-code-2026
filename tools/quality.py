"""Code-quality gate: format + auto-fix silently, then report only what's left (token-cheap).

usage: aoc-lint [PATH ...] [--no-fix] [--max N]
  default PATH: lib tools .claude/hooks days

Stages (all must be clean):
  1. ruff format            PEP 8 layout (auto-applied)
  2. ruff check --fix       PEP 8, validity (pyflakes), bug patterns, complexity (auto-fixes what it safely can)
  3. mypy --strict          type validity
  4. flake8 (wemake, WPS)   readability + design rules
Prints `quality: clean` or one line per issue (capped), exit 1 when not clean.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

from tools.common import ROOT

DEFAULT_PATHS = ("lib", "tools", ".claude/hooks", "days")


def _run(cmd: list[str]) -> list[str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    output = (proc.stdout + proc.stderr).splitlines() if proc.returncode else []
    return [line for line in output if line.strip()]


def _mypy_lines(paths: list[str]) -> list[str]:
    output = _run([sys.executable, "-m", "mypy", "--no-error-summary", "--no-pretty", *paths])
    return [line for line in output if ": error:" in line or ": note:" not in line]


def _tool(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        sys.exit(f"{name} not installed in the project env (uv sync --dev)")
    return found


def collect_issues(paths: list[str], *, fix: bool) -> list[str]:
    """Run every stage and return remaining issues as `path:line CODE message` lines."""
    ruff = _tool("ruff")
    if fix:
        _run([ruff, "format", "-q", *paths])
        _run([ruff, "check", "-q", "--fix", *paths])
    issues = [f"ruff {line}" for line in _run([ruff, "check", "-q", "--output-format", "concise", *paths])]
    issues += [f"mypy {line}" for line in _mypy_lines(paths)]
    issues += [f"wps  {line}" for line in _run([_tool("flake8"), *paths])]
    return [issue.replace(str(ROOT) + "/", "") for issue in issues]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", default=list(DEFAULT_PATHS))
    parser.add_argument("--no-fix", action="store_true")
    parser.add_argument("--max", type=int, default=15, help="max issues printed")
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
