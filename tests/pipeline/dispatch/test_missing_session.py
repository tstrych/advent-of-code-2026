"""advent-of-code-nightly without a session cookie stops with how to set one up, not with a traceback."""

from __future__ import annotations

import pytest

from tools.pipeline import auto
from tools.pipeline.ledger import RunMode
from tools.publishing import pull_request
from tools.website.cookie import NoSessionError

pytestmark = pytest.mark.functional

SETUP = "no Advent of Code session: set ADVENT_OF_CODE_WEBSITE__SESSION"


class AutoStoppedError(Exception):
    """Raised by the stand-in for tools.runtime.fail, carrying its message."""


def stop_auto(message: str) -> None:
    """Stands in for fail(message) in advent-of-code-nightly: records the message without ending the test process."""
    raise AutoStoppedError(message)


def no_session(_day: int, _pipeline: object, _mode: RunMode, _agents: object) -> None:
    """Stands in for run_day when the first Advent of Code request finds no session cookie."""
    raise NoSessionError(SETUP)


def already_synced() -> str:
    """Stands in for pull_request.sync_base without touching git."""
    return "base in sync"


def test_auto_fails_with_the_setup_message(monkeypatch: pytest.MonkeyPatch) -> None:
    """`advent-of-code-nightly 3` without a session stops through fail() and names how to set the session up."""
    monkeypatch.setattr(pull_request, "sync_base", already_synced)
    monkeypatch.setattr(auto, "run_day", no_session)
    monkeypatch.setattr(auto, "fail", stop_auto)
    monkeypatch.setattr("sys.argv", ["advent-of-code-nightly", "3"])
    with pytest.raises(AutoStoppedError, match=SETUP):
        auto.main()
