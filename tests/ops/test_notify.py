"""The SMTP connection follows MailSettings.security, whatever the port; the external SMTP file's port is validated."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import ClassVar

import pytest
from pydantic import SecretStr, ValidationError

from config.sections.automation import MailSettings, SmtpFile, SmtpSecurity
from tools.ops import notify

pytestmark = pytest.mark.unit

STARTTLS_PORT = 587
SMTP_OK = 250


class FakeSmtp(smtplib.SMTP):
    """An unconnected plain SMTP connection recording into `calls` how it was opened and what was called on it."""

    calls: ClassVar[list[str]] = []
    kind: ClassVar[str] = "plain"

    def __init__(self, *_args: object, **_options: object) -> None:
        """Note which smtplib class this connection stands in for; nothing is connected."""
        super().__init__()
        self.calls.append(self.kind)

    def starttls(self, *_args: object, **_options: object) -> tuple[int, bytes]:
        """Record the upgrade."""
        self.calls.append("starttls")
        return SMTP_OK, b""

    def login(self, *_args: object, **_options: object) -> tuple[int, bytes]:
        """Record the login."""
        self.calls.append("login")
        return SMTP_OK, b""

    def send_message(self, *_args: object, **_options: object) -> dict[str, tuple[int, bytes]]:
        """Record the send."""
        self.calls.append("send")
        return {}


class FakeSmtpSsl(FakeSmtp):
    """The implicit-TLS stand-in."""

    kind: ClassVar[str] = "ssl"


@pytest.fixture
def smtp_calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Both smtplib entry points replaced by the recording fakes; returns a fresh record of their calls."""
    calls: list[str] = []
    monkeypatch.setattr(FakeSmtp, "calls", calls)
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSmtpSsl)
    return calls


def mail(security: SmtpSecurity) -> MailSettings:
    """Mail settings on the STARTTLS port with the given security."""
    return MailSettings(smtp_port=STARTTLS_PORT, smtp_user="bot", smtp_password=SecretStr("pw"), security=security)


@pytest.mark.parametrize(
    ("security", "expected"),
    [
        (SmtpSecurity.SSL, ["ssl", "login", "send"]),
        (SmtpSecurity.STARTTLS, ["plain", "starttls", "login", "send"]),
    ],
)
def test_security_picks_the_connection(smtp_calls: list[str], security: SmtpSecurity, expected: list[str]) -> None:
    """SSL opens SMTP_SSL; STARTTLS opens plain SMTP and upgrades it, independent of the port number."""
    notify.deliver(mail(security), EmailMessage())
    assert smtp_calls == expected


def test_smtp_file_port_is_read(project_scratch: Path) -> None:
    """A port in the external file is set, and only the keys written there count."""
    env_file = project_scratch / "smtp.env"
    env_file.write_text(f"SMTP_PORT={STARTTLS_PORT}\n")
    smtp_file = SmtpFile(env_file)
    assert smtp_file.smtp_port == STARTTLS_PORT
    assert "smtp_port" in smtp_file.model_fields_set


def test_smtp_file_zero_port_is_an_error(project_scratch: Path) -> None:
    """Port 0 is not "unset" any more: it fails validation and names the field."""
    env_file = project_scratch / "smtp.env"
    env_file.write_text("SMTP_PORT=0\n")
    with pytest.raises(ValidationError, match="smtp_port"):
        SmtpFile(env_file)
