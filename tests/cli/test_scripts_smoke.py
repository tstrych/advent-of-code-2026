"""Every advent-of-code-* console script declared in pyproject.toml starts and prints its help."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.ops.readme import commands
from tools.process import Completed, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.smoke

HELP_TIMEOUT_S = 30


@pytest.mark.parametrize("script", sorted(commands.console_scripts()))
def test_help_exits_cleanly(script: str) -> None:
    """`<script> --help` exits 0 and prints a usage line, without doing any work."""
    executable = Path(python_executable()).parent / script
    completed = run_in_root_within([str(executable), "--help"], HELP_TIMEOUT_S)
    assert isinstance(completed, Completed), f"{script} --help still running after {HELP_TIMEOUT_S}s"
    assert completed.succeeded, completed.stderr
    assert "usage:" in completed.stdout
