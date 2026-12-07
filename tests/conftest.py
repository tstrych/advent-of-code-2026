"""Shared fixtures: scratch folders and isolated project copies, always inside the project and removed after.

Both live under settings().testing.scratch_root, which git ignores, so the whole-repo tools of this checkout never
see them while a test runs; every folder is unique to its test, so concurrent runs cannot collide.
"""

from __future__ import annotations

import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from hypothesis import HealthCheck
from hypothesis import settings as hypothesis_settings

from config.settings import settings
from tests.isolation import IsolatedProject, forget_git_location
from tools.verify.testing import scratch_root

hypothesis_settings.register_profile(
    "mutation",
    derandomize=True,
    suppress_health_check=[HealthCheck.differing_executors],
)


def pytest_addoption(parser: pytest.Parser) -> None:
    """--answers-day N (repeatable): tests/test_days.py checks only these; `advent-of-code-test N` passes its day."""
    parser.addoption(
        settings().testing.answers_day_option,
        action="append",
        type=int,
        default=[],
        help="check only this day's answers in tests/test_days.py (repeatable; default: every day)",
    )


@pytest.fixture
def project_scratch() -> Iterator[Path]:
    """An empty folder inside the project (never /tmp), deleted with its contents after the test."""
    with tempfile.TemporaryDirectory(prefix=settings().testing.scratch_prefix, dir=scratch_root()) as scratch:
        yield Path(scratch)


@pytest.fixture
def scratch_days(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """The days folder moved into a scratch folder (ADVENT_OF_CODE_PATHS__DAYS) for one test; returns that folder."""
    days = project_scratch / settings().paths.days
    days.mkdir()
    monkeypatch.setenv("ADVENT_OF_CODE_PATHS__DAYS", str(days))
    settings.cache_clear()
    yield days
    settings.cache_clear()


@pytest.fixture
def isolated_project(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[IsolatedProject]:
    """A private copy of the project (tests/isolation.py) whose days/ this process and its commands use.

    Inside a git hook, git exports GIT_DIR and friends pointing at the real repository; they are dropped so every
    git command of the copy finds the copy's own repository from its folder.
    """
    forget_git_location(monkeypatch)
    project = IsolatedProject.copied_to(project_scratch)
    monkeypatch.setenv("PYTHONPATH", str(project.root))
    monkeypatch.setenv("ADVENT_OF_CODE_PATHS__DAYS", str(project.root / settings().paths.days))
    settings.cache_clear()
    yield project
    settings.cache_clear()
