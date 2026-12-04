"""The single home of `sys`: the running interpreter, the standard streams and the recursion limit.

Everything else uses argparse for arguments and `fail(message)` to stop with an error.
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


def fail(message: str | int = 1) -> Never:
    """Stop the process: a message goes to stderr with exit status 1, a number is the exit status."""
    sys.exit(message)
