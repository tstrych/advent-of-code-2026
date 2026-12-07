"""The scratch toy day every advent-of-code-check test here runs against."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.verify.checking.harness import CHECK_DAY, scaffold_check_day


@pytest.fixture
def check_day_folder(scratch_days: Path) -> Path:
    """The toy day scaffolded under the scratch days folder."""
    scaffold_check_day(CHECK_DAY)
    return scratch_days
