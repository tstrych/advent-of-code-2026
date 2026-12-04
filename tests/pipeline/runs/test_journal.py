"""The unattended run's journal: each line is printed and appended to the auto log, with a timestamp."""

from __future__ import annotations

from pathlib import Path

import pytest
import time_machine

from config.settings import settings
from tools.pipeline.journal import log as journal_line

pytestmark = pytest.mark.component

FROZEN_AT = "2026-12-05T05:30:12Z"
STAMP = "2026-12-05 05:30:12Z"


def auto_log() -> Path:
    """The auto log under the scratch logs folder."""
    return Path(settings().paths.logs) / settings().paths.auto_log


@time_machine.travel(FROZEN_AT, tick=False)
def test_line_is_printed_and_appended(scratch_paths: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Two lines go to stdout and, in order, to a freshly created logs folder."""
    journal_line("day03 p1 OK round 1")
    journal_line("day03 p2 STUCK: no plan")
    lines = [f"{STAMP} day03 p1 OK round 1", f"{STAMP} day03 p2 STUCK: no plan"]
    assert capsys.readouterr().out.splitlines() == lines
    assert auto_log().read_text().splitlines() == lines
    assert auto_log().is_relative_to(scratch_paths)
