"""A private copy of the project for the tests that plant toy days or lint canaries.

Each copy lives in its own folder under settings().testing.scratch_root, which git ignores, so the whole-repo tools
of this checkout (deptry, tach, typos) never see what a test plants there; it is its own git repository and is
removed after the test. In-process code reaches its days through ADVENT_OF_CODE_PATHS__DAYS. Commands run inside it with
`python -P` (the working directory is not put on sys.path) and PYTHONPATH set to the copy, so there
config.settings.project_root() is the copy: its days, its pyproject.toml, its working directory. Two concurrent or
randomly ordered runs therefore never share a day folder, and neither sees the other's canaries.
"""

from __future__ import annotations

import shutil
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest

from config.settings import project_root, settings
from tools.process import Completed, Expired, run_in_root, run_in_root_within
from tools.runtime import python_executable

COPIED_FOLDERS = ("config", "lib", "tools")
COPIED_FILES = (
    "days/__init__.py",
    "days/conftest.py",
    "tests/__init__.py",
    "tests/beartype_plugin.py",
    "tests/conftest.py",
    "tests/isolation.py",
    "tests/isolation_probe.py",
    "tests/test_days.py",
    "pyproject.toml",
    "tach.toml",
    ".flake8",
    "_typos.toml",
)
PROBE = "tests.isolation_probe"
GIT_LOCATION_VARIABLES = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_PREFIX",
)
PROBE_OUTPUT = "probe-output.txt"


def forget_git_location(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drop what a git hook exports (GIT_DIR and friends), so git finds each repository from its own folder."""
    for git_variable in GIT_LOCATION_VARIABLES:
        monkeypatch.delenv(git_variable, raising=False)


@dataclass(frozen=True)
class IsolatedProject:
    """The copy's root folder, and how to run a module of the project inside it."""

    root: Path

    @classmethod
    def copied_to(cls, folder: Path) -> IsolatedProject:
        """Copy the code, configuration and test plugins (never .env, inputs or days) into `folder`; git-init it."""
        source = project_root()
        skipped = shutil.ignore_patterns(*settings().lint.skipped_dirs)
        for name in COPIED_FOLDERS:
            shutil.copytree(source / name, folder / name, ignore=skipped)
        for name in COPIED_FILES:
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / name, folder / name)
        run_in_root([settings().publishing.git, "-C", str(folder), "init", "-q"]).checked()
        return cls(folder)

    def command(self, module: str, arguments: Sequence[str]) -> list[str]:
        """`python -P -m module arguments...`: with PYTHONPATH on the copy, the copy's code runs."""
        return [python_executable(), "-P", "-m", module, *arguments]

    def run(self, module: str, *arguments: str) -> Completed:
        """Run a module of the copy to its end."""
        return run_in_root(self.command(module, arguments))

    def run_within(self, timeout_s: float, module: str, *arguments: str) -> Completed | Expired:
        """Run a module of the copy, killed after `timeout_s` seconds."""
        return run_in_root_within(self.command(module, arguments), timeout_s)

    def probe(self, *arguments: str) -> list[str]:
        """The lines tests/isolation_probe.py writes inside the copy; AssertionError with its output if it failed."""
        output = self.root / PROBE_OUTPUT
        completed = self.run(PROBE, str(output), *arguments)
        assert completed.succeeded, completed.output
        return output.read_text().splitlines()

    def relative(self, path: Path) -> str:
        """A path inside the copy, relative to the copy's root (as the copy's tools print it)."""
        return str(path.relative_to(self.root))
