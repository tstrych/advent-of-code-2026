"""The no-comments rule: code explains itself through names, types and docstrings.

Every `#` comment token is an issue, which also rules out `# noqa` and `# type: ignore` hacks.
"""

from __future__ import annotations

import tokenize
from pathlib import Path

from config.settings import settings
from tools.lint.sources import python_files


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
