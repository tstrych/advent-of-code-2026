"""The review-loop tests never write logs/auto.log."""

from __future__ import annotations

import pytest

from tools.pipeline.review import phase


def ignore_log(_message: str) -> None:
    """Drop a journal line."""


@pytest.fixture(autouse=True)
def quiet(monkeypatch: pytest.MonkeyPatch) -> None:
    """No journal lines from the loop."""
    monkeypatch.setattr(phase, "log", ignore_log)
