"""Send a status email over SMTP (e.g. a Gmail bot account with an app password).

Reads SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASSWORD / MAIL_TO / MAIL_FROM from
(1) the process environment, else (2) the env file named by "smtp_env" in .aoc-auto.json
(a dotenv file kept outside the repo). Optional "email" in .aoc-auto.json overrides MAIL_TO.
Nothing secret is copied into this repo.

  aoc-notify "subject" "body"      (test it)
"""

from __future__ import annotations

import json
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path
from typing import TypedDict

from tools.common import ROOT

KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "MAIL_TO", "MAIL_FROM")
REQUIRED_KEYS = ("SMTP_USER", "SMTP_PASSWORD", "MAIL_TO")
DEFAULT_SMTP_ENV = "~/.config/aoc/smtp.env"
DEFAULT_SMTP_HOST = "smtp.gmail.com"
SSL_PORT = 465
SMTP_TIMEOUT_S = 60


class AutoConfig(TypedDict, total=False):
    """Settings in .aoc-auto.json (every key optional)."""

    plan_model: str
    impl_model: str
    budget_usd: float
    timeout_s: float
    last_day: int
    grace_hours: float
    rerun: bool
    smtp_env: str
    email: str
    claude_bin: str


def config() -> AutoConfig:
    """The .aoc-auto.json settings, or {} if the file is missing."""
    config_path = ROOT / ".aoc-auto.json"
    if not config_path.exists():
        return {}
    settings: AutoConfig = json.loads(config_path.read_text())
    return settings


def read_env_file(env_path: Path) -> dict[str, str]:
    """KEY=VALUE lines of a dotenv file (comments, blanks and surrounding quotes stripped)."""
    if not env_path.exists():
        return {}
    settings: dict[str, str] = {}
    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, setting = line.split("=", 1)
            settings[key.strip()] = setting.strip().strip('"').strip("'")
    return settings


def smtp_settings() -> dict[str, str]:
    """SMTP settings: env file first, overridden by the process environment, then by config "email"."""
    auto_config = config()
    settings = read_env_file(Path(auto_config.get("smtp_env", DEFAULT_SMTP_ENV)).expanduser())
    present = [key for key in KEYS if os.environ.get(key)]
    settings.update({key: os.environ[key] for key in present})
    recipient = auto_config.get("email")
    if recipient:
        settings["MAIL_TO"] = recipient
    return settings


def _deliver(settings: dict[str, str], message: EmailMessage) -> None:
    """Log in and send: implicit SSL on port 465, STARTTLS otherwise."""
    host = settings.get("SMTP_HOST", DEFAULT_SMTP_HOST)
    port = int(settings.get("SMTP_PORT", str(SSL_PORT)))
    context = ssl.create_default_context()
    if port == SSL_PORT:
        smtp: smtplib.SMTP = smtplib.SMTP_SSL(host, port, context=context, timeout=SMTP_TIMEOUT_S)
    else:
        smtp = smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT_S)
    with smtp:
        if port != SSL_PORT:
            smtp.starttls(context=context)
        smtp.login(settings["SMTP_USER"], settings["SMTP_PASSWORD"])
        smtp.send_message(message)


def send(subject: str, body: str) -> bool:
    """Email `body`; on missing settings or SMTP failure print it to stderr and return False."""
    settings = smtp_settings()
    if not all(settings.get(key) for key in REQUIRED_KEYS):
        print(f"[email not configured] {subject}\n{body}", file=sys.stderr)
        return False
    message = EmailMessage()
    message["From"] = settings.get("MAIL_FROM") or f"AoC bot <{settings['SMTP_USER']}>"
    message["To"] = settings["MAIL_TO"]
    message["Subject"] = subject
    message.set_content(body)
    try:
        _deliver(settings, message)
    except (smtplib.SMTPException, OSError) as error:
        print(f"[email failed: {error}] {subject}\n{body}", file=sys.stderr)
        return False
    return True


def main() -> None:
    """CLI entry point: aoc-notify SUBJECT BODY."""
    subject, body = sys.argv[1], sys.argv[2]
    print("sent" if send(subject, body) else "not sent")


if __name__ == "__main__":
    main()
