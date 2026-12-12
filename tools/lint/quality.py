"""Code-quality gate: format and auto-fix silently, then report only what is left.

usage: advent-of-code-lint [PATH ...] [--no-fix] [--max N]
  no PATH: the whole repository (settings().lint.repo_paths) plus the repo-wide stages

Path stages (every run):
  ruff format + ruff check --fix   PEP 8 layout and safe fixes, applied silently
  ruff check                       PEP 8, validity, bug patterns, complexity <= 10, annotations, security,
                                   builtin shadowing, function size (statements/branches/args/returns)
  mypy --strict                    type validity
  wemake (flake8, WPS)             readability and design limits
  comments                         no `#` comments, so no noqa / type-ignore hacks either
  const                            no module-level UPPER_CASE constants outside config/ and constants.py
  none                             no None as a value: optional annotations and None defaults
  exit                             the process stops only through tools.runtime (fail / exit_with)
  falsy                            no 0 / "" standing in for "not given" or "nothing" (FALSY001)
  name                             no module or package called utils, helpers, common, core, ... (NAME001)
  test home                        no test inside a day's solution/: it belongs in tests/unit/ (TESTHOME001)
  vulture + pyscn deadcode         unused and unreachable code
  pyscn clones                     duplicated code
  typos                            misspelled names
  pylint too-many-lines            modules over 200 lines (split them)
  package size                     packages over 8 modules that the paths are in or contain (split them)
Repo stages (whole-repository runs only):
  tach + pyscn deps                declared architecture layers, import cycles
  same name                        one public function / class name defined in two modules (NAME002)
  deptry                           imports of undeclared packages
  retired names                    an abbreviation in settings().lint.retired_names in a tracked file (RET001)
Prints `quality: clean` or one line per issue (capped, so it stays short enough to act on).
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping

from config.settings import project_root, settings
from tools.lint import size, stages
from tools.lint.comments import comment_issues
from tools.lint.rules import constants, exits, falsy, homes, names, optionals, retired
from tools.runtime import exit_with, fail

type PathStage = Callable[[list[str]], list[str]]
type RepoStage = Callable[[], list[str]]


def path_stages() -> Mapping[str, PathStage]:
    """Label -> stage for every stage that checks the given paths, in reporting order."""
    return {
        "ruff": stages.ruff_issues,
        "mypy": stages.mypy_issues,
        "wps ": stages.wemake_issues,
        "cmt ": comment_issues,
        "const": constants.const_issues,
        "none": optionals.none_issues,
        "exit": exits.exit_issues,
        "falsy": falsy.falsy_issues,
        "name": names.module_name_issues,
        "home": homes.test_home_issues,
        "dead": stages.dead_code_issues,
        "dup ": stages.clone_issues,
        "typo": stages.spelling_issues,
        "long": size.file_length_issues,
        "pkg ": size.package_size_issues,
    }


def repo_stages() -> Mapping[str, RepoStage]:
    """Label -> stage for the whole-repository stages."""
    return {
        "arch": stages.architecture_issues,
        "same": names.duplicate_name_issues,
        "ret ": retired.retired_name_issues,
        "deps": stages.dependency_issues,
    }


def collect_issues(paths: list[str], *, fix: bool, repo_wide: bool = False) -> list[str]:
    """Run every stage and return remaining issues as `stage path:line CODE message` lines."""
    root = project_root()
    existing = [path for path in paths if (root / path).exists()]
    if fix:
        stages.format_and_fix(existing)
    path_issues = ((label, stage(existing)) for label, stage in path_stages().items())
    issues = [f"{label} {line}" for label, stage_lines in path_issues for line in stage_lines]
    if repo_wide:
        repo_issues = [(label, stage()) for label, stage in repo_stages().items()]
        issues.extend(f"{label} {line}" for label, stage_lines in repo_issues for line in stage_lines)
    return [issue.replace(f"{root}/", "") for issue in issues]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--no-fix", action="store_true")
    parser.add_argument("--max", type=int, default=settings().lint.max_issues, help="max issues printed")
    args = parser.parse_args()

    paths = args.paths or list(settings().lint.repo_paths)
    try:
        issues = collect_issues(paths, fix=not args.no_fix, repo_wide=not args.paths)
    except FileNotFoundError as missing_tool:
        fail(str(missing_tool))
    if not issues:
        print("quality: clean")
        return
    print(f"quality: {len(issues)} issue(s)")
    print("\n".join(issues[: args.max]))
    if len(issues) > args.max:
        print(f"... {len(issues) - args.max} more (advent-of-code-lint --max {len(issues)})")
    exit_with(1)


if __name__ == "__main__":
    main()
