"""Every aoc-* console script declared in pyproject.toml starts and prints its help."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from config.settings import project_root
from tools.process import Completed, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.smoke

HELP_TIMEOUT_S = 30


def console_scripts() -> list[str]:
    """The names under [project.scripts]."""
    pyproject = tomllib.loads((project_root() / "pyproject.toml").read_text())
    return sorted(pyproject["project"]["scripts"])


@pytest.mark.parametrize("script", console_scripts())
def test_help_exits_cleanly(script: str) -> None:
    """`<script> --help` exits 0 and prints a usage line, without doing any work."""
    executable = Path(python_executable()).parent / script
    completed = run_in_root_within([str(executable), "--help"], HELP_TIMEOUT_S)
    assert isinstance(completed, Completed), f"{script} --help still running after {HELP_TIMEOUT_S}s"
    assert completed.succeeded, completed.stderr
    assert "usage:" in completed.stdout
