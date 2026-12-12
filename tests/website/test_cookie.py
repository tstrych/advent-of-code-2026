"""Where the session cookie comes from: the settings first, then the session file, then the Keychain.

Settings are replaced by an WebsiteSettings with fake values and the Keychain tool by a recorder, so no real
secret, file or Keychain item is ever read.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import Field, SecretStr

from config.sections.solving import WebsiteSettings
from lib.records import MutableRecord, Record
from tools.process import Completed
from tools.website import cookie

FROM_SETTINGS = "cookie-from-settings"
FROM_FILE = "cookie-from-file"
FROM_KEYCHAIN = "cookie-from-keychain"
SERVICE = "fake-advent-of-code-service"
TOOL = "fake-keychain-tool"


class SettingsView(Record):
    """The one section of the settings the cookie lookup reads."""

    website: WebsiteSettings


class FakeKeychain(MutableRecord):
    """Stands in for run_in_root: answers the Keychain lookup with `status` and `stdout`, recording each command."""

    status: int
    stdout: str
    commands: list[tuple[str, ...]] = Field(default_factory=list)

    def __call__(self, command: Sequence[str]) -> Completed:
        """The finished lookup."""
        self.commands.append(tuple(command))
        return Completed(command=tuple(command), status=self.status, stdout=self.stdout, stderr="")


def use_settings(monkeypatch: pytest.MonkeyPatch, session: str, session_file: Path) -> None:
    """The cookie lookup sees these settings, the fake Keychain tool and the fake service."""
    website = WebsiteSettings(
        session=SecretStr(session), session_file=session_file, keychain_service=SERVICE, keychain_tool=TOOL
    )
    monkeypatch.setattr(cookie, "settings", lambda: SettingsView(website=website))


def use_keychain(monkeypatch: pytest.MonkeyPatch, keychain: FakeKeychain) -> None:
    """The fake Keychain tool is on PATH and answers through `keychain`."""
    monkeypatch.setattr("shutil.which", lambda name: f"/fake/bin/{name}")
    monkeypatch.setattr(cookie, "run_in_root", keychain)


@pytest.mark.unit
def test_settings_win(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """A session in the settings is used even when the file exists too."""
    session_file = project_scratch / "session"
    session_file.write_text(FROM_FILE)
    use_settings(monkeypatch, FROM_SETTINGS, session_file)
    assert cookie.find_session() == FROM_SETTINGS


@pytest.mark.unit
def test_session_file_is_next(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """Without a session in the settings, the file's stripped content is the cookie and the Keychain is not asked."""
    session_file = project_scratch / "session"
    session_file.write_text(f"  {FROM_FILE}\n")
    keychain = FakeKeychain(status=0, stdout=FROM_KEYCHAIN)
    use_settings(monkeypatch, "", session_file)
    use_keychain(monkeypatch, keychain)
    assert cookie.find_session() == FROM_FILE
    assert not keychain.commands


@pytest.mark.unit
def test_keychain_is_last(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """Neither settings nor file: the Keychain item of the configured service is read with the configured tool."""
    keychain = FakeKeychain(status=0, stdout=f"{FROM_KEYCHAIN}\n")
    use_settings(monkeypatch, "", project_scratch / "absent")
    use_keychain(monkeypatch, keychain)
    assert cookie.find_session() == FROM_KEYCHAIN
    assert keychain.commands == [(TOOL, "find-generic-password", "-s", SERVICE, "-w")]


@pytest.mark.parametrize(("status", "stdout"), [(1, FROM_KEYCHAIN), (0, "  \n")])
@pytest.mark.unit
def test_missing_or_empty_item_is_no_session(
    monkeypatch: pytest.MonkeyPatch, project_scratch: Path, status: int, stdout: str
) -> None:
    """A failed lookup or an empty password raises NoSessionError naming every place a session can be set."""
    use_settings(monkeypatch, "", project_scratch / "absent")
    use_keychain(monkeypatch, FakeKeychain(status=status, stdout=stdout))
    with pytest.raises(cookie.NoSessionError, match=SERVICE) as raised:
        cookie.find_session()
    assert "ADVENT_OF_CODE_WEBSITE__SESSION" in str(raised.value)
