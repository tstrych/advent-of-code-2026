"""Every aoc-* console script declared in pyproject.toml starts and prints its help."""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

import pytest

from config.settings import project_root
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
    completed = subprocess.run(
        [str(executable), "--help"],
        cwd=project_root(),
        capture_output=True,
        text=True,
        timeout=HELP_TIMEOUT_S,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "usage:" in completed.stdout
