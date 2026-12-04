"""Code-quality gate: format and auto-fix silently, then report only what is left.

usage: aoc-lint [PATH ...] [--no-fix] [--max N]
  no PATH: the whole repository (lib, tools, hooks, tests, days) plus the repo-wide stages

Path stages (every run):
  ruff format + ruff check --fix   PEP 8 layout and safe fixes, applied silently
  ruff check                       PEP 8, validity, bug patterns, complexity <= 10, annotations, security,
                                   builtin shadowing, function size (statements/branches/args/returns)
  mypy --strict                    type validity
  wemake (flake8, WPS)             readability and design limits
  comments                         no `#` comments, so no noqa / type-ignore hacks either
  vulture + pyscn deadcode         unused and unreachable code
  pyscn clones                     duplicated code
  typos                            misspelled names
  pylint too-many-lines            modules over 200 lines (split them)
Repo stages (whole-repository runs only):
  tach + pyscn deps                declared architecture layers, import cycles
  package size                     packages over 8 modules (split into subpackages)
  deptry                           imports of undeclared packages
Prints `quality: clean` or one line per issue (capped, so it stays short enough to act on).
"""

from __future__ import annotations

import argparse
import sys

from tools.common import ROOT
from tools.lint import size, stages
from tools.lint.comments import comment_issues

REPO_PATHS = ("lib", "tools", ".claude/hooks", "tests", "days")
DEFAULT_MAX_ISSUES = 15
ROOT_PREFIX = f"{ROOT}/"
PATH_STAGES = (
    ("ruff", stages.ruff_issues),
    ("mypy", stages.mypy_issues),
    ("wps ", stages.wemake_issues),
    ("cmt ", comment_issues),
    ("dead", stages.dead_code_issues),
    ("dup ", stages.clone_issues),
    ("typo", stages.spelling_issues),
    ("long", size.file_length_issues),
)
REPO_STAGES = (
    ("arch", stages.architecture_issues),
    ("pkg ", size.package_size_issues),
    ("deps", stages.dependency_issues),
)


def collect_issues(paths: list[str], *, fix: bool, repo_wide: bool = False) -> list[str]:
    """Run every stage and return remaining issues as `stage path:line CODE message` lines."""
    existing = [path for path in paths if (ROOT / path).exists()]
    if fix:
        stages.format_and_fix(existing)
    issues = [f"{label} {line}" for label, stage in PATH_STAGES for line in stage(existing)]
    if repo_wide:
        repo_issues = [(label, stage()) for label, stage in REPO_STAGES]
        issues.extend(f"{label} {line}" for label, stage_lines in repo_issues for line in stage_lines)
    return [issue.replace(ROOT_PREFIX, "") for issue in issues]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--no-fix", action="store_true")
    parser.add_argument("--max", type=int, default=DEFAULT_MAX_ISSUES, help="max issues printed")
    args = parser.parse_args()

    repo_wide = not args.paths
    issues = collect_issues(args.paths or list(REPO_PATHS), fix=not args.no_fix, repo_wide=repo_wide)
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
