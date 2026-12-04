"""Shared fixtures: scratch folders and throwaway day folders, always inside the project and removed after."""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from hypothesis import HealthCheck
from hypothesis import settings as hypothesis_settings

from config.settings import project_root, settings
from tools.day_files import day_dir

hypothesis_settings.register_profile(
    "mutation",
    derandomize=True,
    suppress_health_check=[HealthCheck.differing_executors],
)


class DayReservations:
    """Unused day numbers handed to one test; their folders are removed when it ends."""

    def __init__(self) -> None:
        """Start with no day reserved."""
        self.reserved: list[int] = []

    def __call__(self, day: int) -> int:
        """Reserve `day`; fails the test when days/dayNN already exists (a real day is never touched)."""
        if day_dir(day).exists():
            pytest.fail(f"{day_dir(day)} already exists; a test must never touch a real day")
        self.reserved.append(day)
        return day

    def release(self) -> None:
        """Delete every reserved day folder."""
        for day in self.reserved:
            shutil.rmtree(day_dir(day), ignore_errors=True)


@pytest.fixture
def project_scratch() -> Iterator[Path]:
    """An empty folder inside the project (never /tmp), deleted with its contents after the test."""
    with tempfile.TemporaryDirectory(prefix=settings().testing.scratch_prefix, dir=project_root()) as scratch:
        yield Path(scratch)


@pytest.fixture
def throwaway_day() -> Iterator[DayReservations]:
    """Reserve unused day numbers (e.g. 97, 98) for one test; their days/dayNN folders are removed afterwards."""
    reservations = DayReservations()
    yield reservations
    reservations.release()
