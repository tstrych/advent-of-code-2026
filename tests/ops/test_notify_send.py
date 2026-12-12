"""Which SMTP settings win, and what send() does when mail is unconfigured, delivered or failing.

Every ADVENT_OF_CODE_MAIL__* value is set by the test and the external file is a scratch file, so no real SMTP setting
is read; delivery is replaced, so nothing is ever sent.
"""

from __future__ import annotations

import smtplib
from collections.abc import Iterator
from email.message import EmailMessage
from pathlib import Path

import pytest
from pydantic import ConfigDict, Field, SecretStr

from config.sections.automation import MailSettings
from config.settings import settings
from lib.records import MutableRecord, Record
from tools.ops import notify

EXPLICIT_HOST = "smtp.explicit.example"
EXPLICIT_PORT = 2525
FILE_USER = "file-bot"
FILE_CREDENTIAL = "fake-file-password"
RECIPIENT = "me@example.com"
SUBJECT = "day 05: solved"
BODY = "both parts right"
SMTP_AUTH_FAILED = 535
UNUSED_KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "MAIL_TO", "MAIL_FROM")


@pytest.fixture
def mail_environment(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Every ADVENT_OF_CODE_MAIL__* field set (host and port non-empty, the rest blank); returns the external file."""
    env_file = project_scratch / "smtp.env"
    for key in UNUSED_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("ADVENT_OF_CODE_MAIL__ENV_FILE", str(env_file))
    monkeypatch.setenv("ADVENT_OF_CODE_MAIL__SMTP_HOST", EXPLICIT_HOST)
    monkeypatch.setenv("ADVENT_OF_CODE_MAIL__SMTP_PORT", str(EXPLICIT_PORT))
    for blank in ("SMTP_USER", "SMTP_PASSWORD", "MAIL_TO", "MAIL_FROM"):
        monkeypatch.setenv(f"ADVENT_OF_CODE_MAIL__{blank}", "")
    settings.cache_clear()
    yield env_file
    settings.cache_clear()


class DeliverySpy(MutableRecord):
    """Stands in for deliver: records each message instead of sending it."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    sent: list[EmailMessage] = Field(default_factory=list)

    def __call__(self, _mail: MailSettings, message: EmailMessage) -> None:
        """Record the message."""
        self.sent.append(message)


class FailingDelivery(Record):
    """Stands in for deliver when the SMTP server or the network fails."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    failure: Exception

    def __call__(self, _mail: MailSettings, _message: EmailMessage) -> None:
        """Raise the failure."""
        raise self.failure


class SendSpy(MutableRecord):
    """Stands in for send: records each subject and body and reports them sent."""

    sent: list[tuple[str, str]] = Field(default_factory=list)

    def __call__(self, subject: str, body: str) -> bool:
        """Record and succeed."""
        self.sent.append((subject, body))
        return True


def configured_mail() -> MailSettings:
    """Settings with a login and a recipient."""
    return MailSettings(smtp_user=FILE_USER, smtp_password=SecretStr(FILE_CREDENTIAL), mail_to=RECIPIENT)


@pytest.mark.unit
def test_non_empty_settings_win_over_the_file(mail_environment: Path) -> None:
    """Explicit non-empty values win; blank ones (`SMTP_USER=`) fall back to the file's values."""
    mail_environment.write_text(
        f"SMTP_HOST=smtp.file.example\nSMTP_PORT=587\nSMTP_USER={FILE_USER}\n"
        f"SMTP_PASSWORD={FILE_CREDENTIAL}\nMAIL_TO={RECIPIENT}\n"
    )
    mail = notify.mail_settings()
    assert (mail.smtp_host, mail.smtp_port) == (EXPLICIT_HOST, EXPLICIT_PORT)
    assert (mail.smtp_user, mail.mail_to) == (FILE_USER, RECIPIENT)
    assert mail.smtp_password.get_secret_value() == FILE_CREDENTIAL
    assert notify.is_configured(mail)


@pytest.mark.unit
@pytest.mark.usefixtures("mail_environment")
def test_no_file_leaves_mail_unconfigured() -> None:
    """Without the external file and with blank settings there is no login, so mail is not configured."""
    assert not notify.is_configured(notify.mail_settings())


@pytest.mark.functional
def test_unconfigured_mail_goes_to_stderr(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """No login: nothing is delivered, the message is written to stderr, send() says it was not sent."""
    spy = DeliverySpy()
    monkeypatch.setattr(notify, "mail_settings", MailSettings)
    monkeypatch.setattr(notify, "deliver", spy)
    assert not notify.send(SUBJECT, BODY)
    assert not spy.sent
    assert capsys.readouterr().err.startswith(f"[email not configured] {SUBJECT}\n{BODY}")


@pytest.mark.functional
def test_configured_mail_is_addressed(monkeypatch: pytest.MonkeyPatch) -> None:
    """A delivered message is from the bot account (when no sender is set), to the recipient, with the subject."""
    spy = DeliverySpy()
    monkeypatch.setattr(notify, "mail_settings", configured_mail)
    monkeypatch.setattr(notify, "deliver", spy)
    assert notify.send(SUBJECT, BODY)
    message = spy.sent[0]
    headers = (message["From"], message["To"], message["Subject"])
    assert headers == (f"Advent of Code bot <{FILE_USER}>", RECIPIENT, SUBJECT)
    assert message.get_content().strip() == BODY


@pytest.mark.parametrize(
    "failure",
    [smtplib.SMTPAuthenticationError(SMTP_AUTH_FAILED, b"bad login"), ConnectionRefusedError()],
)
@pytest.mark.functional
def test_delivery_failure_is_reported_not_raised(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], failure: Exception
) -> None:
    """An SMTP or network error does not crash the run: it is written to stderr and send() returns False."""
    monkeypatch.setattr(notify, "mail_settings", configured_mail)
    monkeypatch.setattr(notify, "deliver", FailingDelivery(failure=failure))
    assert not notify.send(SUBJECT, BODY)
    assert capsys.readouterr().err.startswith("[email failed:")


@pytest.mark.functional
def test_cli_says_whether_it_sent(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """`advent-of-code-notify SUBJECT BODY` passes both on and prints "sent" or "not sent"."""
    spy = SendSpy()
    monkeypatch.setattr(notify, "send", spy)
    monkeypatch.setattr("sys.argv", ["advent-of-code-notify", SUBJECT, BODY])
    notify.main()
    assert spy.sent == [(SUBJECT, BODY)]
    assert capsys.readouterr().out.strip() == "sent"
