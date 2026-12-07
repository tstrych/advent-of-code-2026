"""No session cookie: the library raises NoSessionError, only the `advent-of-code-site` CLI turns it into an exit."""

from __future__ import annotations

import pytest

from tools.website import api, cookie

MESSAGE = "no Advent of Code session: set it up"


def missing_session() -> str:
    """Stands in for find_session when nothing is configured."""
    raise cookie.NoSessionError(MESSAGE)


@pytest.mark.unit
def test_library_call_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fetching a page raises NoSessionError instead of exiting the process."""
    monkeypatch.setattr(api, "find_session", missing_session)
    with pytest.raises(cookie.NoSessionError, match=MESSAGE):
        api.get_page("day/1")


class StoppedError(Exception):
    """Raised by the stand-in for tools.runtime.fail, carrying its message."""


def stop(message: str) -> None:
    """Stands in for fail(message): records the message without ending the test process."""
    raise StoppedError(message)


@pytest.mark.unit
def test_cli_fails_with_the_setup_message(monkeypatch: pytest.MonkeyPatch) -> None:
    """`advent-of-code-site puzzle 1` without a session stops through fail() with how to set one up."""
    monkeypatch.setattr(api, "find_session", missing_session)
    monkeypatch.setattr(api, "fail", stop)
    monkeypatch.setattr("sys.argv", ["advent-of-code-site", "puzzle", "1"])
    with pytest.raises(StoppedError, match=MESSAGE):
        api.main()


@pytest.mark.regression
def test_no_keychain_tool_means_no_session(monkeypatch: pytest.MonkeyPatch) -> None:
    """On Linux CI there is no `security` command: the lookup reports no session instead of crashing the guard."""
    monkeypatch.setenv("PATH", "")
    with pytest.raises(cookie.NoSessionError):
        cookie.keychain_session("advent-of-code-session")
