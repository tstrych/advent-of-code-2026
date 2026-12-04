"""tools.runtime's two ways out: fail(message) for errors, exit_with(status) for a plain status."""

from __future__ import annotations

import pytest

from tools.process import run_in_root
from tools.runtime import python_executable

pytestmark = pytest.mark.functional

QUIET_STATUS = 3


def test_fail_writes_stderr_and_exits_one() -> None:
    """The message goes to stderr only; the status is always 1."""
    completed = run_in_root([python_executable(), "-c", "from tools.runtime import fail; fail('no session')"])
    assert (completed.status, completed.stdout, completed.stderr) == (1, "", "no session\n")


def test_exit_with_prints_nothing() -> None:
    """exit_with stops with exactly the given status and no output."""
    code = f"from tools.runtime import exit_with; exit_with({QUIET_STATUS})"
    completed = run_in_root([python_executable(), "-c", code])
    assert (completed.status, completed.output) == (QUIET_STATUS, "")
