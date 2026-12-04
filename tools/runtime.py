"""The single home of `sys`: the running interpreter, the standard streams and the recursion limit.

Everything else uses argparse for arguments, `fail(message)` to stop with an error and `exit_with(status)` to
stop with a given exit status; nothing else calls sys.exit, parser.exit or raises SystemExit (lint rule EXIT001).
"""

from __future__ import annotations

import sys
from typing import Never


def python_executable() -> str:
    """Path of the interpreter running this process (the project's venv Python)."""
    return sys.executable


def warn(message: str) -> None:
    """Write one message to stderr."""
    print(message, file=sys.stderr)


def read_stdin() -> str:
    """All of standard input."""
    return sys.stdin.read()


def allow_deep_recursion(limit: int) -> None:
    """Raise the recursion limit for deep memoised recursion in solutions."""
    sys.setrecursionlimit(limit)


def fail(message: str) -> Never:
    """Stop the process with an error: the message goes to stderr, the exit status is 1."""
    warn(message)
    sys.exit(1)


def exit_with(status: int) -> Never:
    """Stop the process with this exit status and nothing printed."""
    sys.exit(status)
