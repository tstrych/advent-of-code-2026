"""The no-comments rule: code explains itself through names, types and docstrings.

Every `#` comment token is an issue, which also rules out `# noqa` and `# type: ignore` hacks.
"""

from __future__ import annotations

import tokenize
from pathlib import Path

from config.settings import project_root, settings


def _kept(candidate: Path) -> bool:
    skipped = settings().lint.skipped_dirs
    return set(skipped).isdisjoint(candidate.relative_to(project_root()).parts)


def python_files(paths: list[str]) -> list[Path]:
    """Every .py file under the given repo-relative paths, skipping environments and caches."""
    found: list[Path] = []
    for raw in paths:
        path = project_root() / raw
        if path.is_file() and path.suffix == ".py":
            found.append(path)
        elif path.is_dir():
            found.extend(candidate for candidate in sorted(path.rglob("*.py")) if _kept(candidate))
    return found


def _comment_issue(path: Path, token: tokenize.TokenInfo) -> str:
    line_number = token.start[0]
    preview = token.string[: settings().lint.comment_preview]
    return f"{path}:{line_number} CMT comment not allowed: {preview}"


def _file_comments(path: Path) -> list[str]:
    with path.open("rb") as source:
        tokens = list(tokenize.tokenize(source.readline))
    return [_comment_issue(path, token) for token in tokens if token.type == tokenize.COMMENT]


def comment_issues(paths: list[str]) -> list[str]:
    """One issue per `#` comment in the given paths."""
    return [issue for path in python_files(paths) for issue in _file_comments(path)]
