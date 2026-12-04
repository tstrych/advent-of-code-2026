"""Send a status email over SMTP (e.g. a Gmail bot account with an app password).

The SMTP settings are `settings().mail` (AOC_MAIL__* in the environment or .env) merged with the optional
dotenv file at `settings().mail.env_file`, kept outside the repo, whose keys are unprefixed:
SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASSWORD / MAIL_TO / MAIL_FROM. Non-empty AOC_MAIL__* values win
over the file. Nothing secret is copied into this repo.

  aoc-notify "subject" "body"      (test it)
"""

from __future__ import annotations

import argparse
import smtplib
import ssl
from email.message import EmailMessage

from pydantic import SecretStr

from config.sections.automation import MailSettings, SmtpFile, SmtpSecurity
from config.settings import settings
from tools.runtime import warn


def _filled(setting: object) -> bool:
    """A setting that carries a value: non-empty text, a non-empty secret, a non-zero number."""
    if isinstance(setting, SecretStr):
        return bool(setting.get_secret_value())
    return bool(setting)


def mail_settings() -> MailSettings:
    """The SMTP settings: explicit non-empty AOC_MAIL__* values, else the external env file, else the defaults."""
    configured = settings().mail
    smtp_file = SmtpFile(configured.env_file.expanduser())
    explicit = {name for name in configured.model_fields_set if _filled(getattr(configured, name))}
    from_file = {
        name: getattr(smtp_file, name)
        for name in smtp_file.model_fields_set
        if name not in explicit and _filled(getattr(smtp_file, name))
    }
    return MailSettings.model_validate({**configured.model_dump(), **from_file})


def is_configured(mail: MailSettings) -> bool:
    """True when the login and the recipient are known."""
    return all((mail.smtp_user, mail.smtp_password.get_secret_value(), mail.mail_to))


def deliver(mail: MailSettings, message: EmailMessage) -> None:
    """Log in and send over implicit TLS or STARTTLS, as `mail.security` says."""
    context = ssl.create_default_context()
    implicit_ssl = mail.security is SmtpSecurity.SSL
    if implicit_ssl:
        smtp: smtplib.SMTP = smtplib.SMTP_SSL(mail.smtp_host, mail.smtp_port, context=context, timeout=mail.timeout_s)
    else:
        smtp = smtplib.SMTP(mail.smtp_host, mail.smtp_port, timeout=mail.timeout_s)
    with smtp:
        if not implicit_ssl:
            smtp.starttls(context=context)
        smtp.login(mail.smtp_user, mail.smtp_password.get_secret_value())
        smtp.send_message(message)


def send(subject: str, body: str) -> bool:
    """Email `body`; on missing settings or SMTP failure write it to stderr and return False."""
    mail = mail_settings()
    if not is_configured(mail):
        warn(f"[email not configured] {subject}\n{body}")
        return False
    message = EmailMessage()
    message["From"] = mail.mail_from or f"AoC bot <{mail.smtp_user}>"
    message["To"] = mail.mail_to
    message["Subject"] = subject
    message.set_content(body)
    try:
        deliver(mail, message)
    except (smtplib.SMTPException, OSError) as error:
        warn(f"[email failed: {error}] {subject}\n{body}")
        return False
    return True


def main() -> None:
    """CLI entry point: aoc-notify SUBJECT BODY."""
    parser = argparse.ArgumentParser(description="Send a test status e-mail.")
    parser.add_argument("subject")
    parser.add_argument("body")
    args = parser.parse_args()
    print("sent" if send(args.subject, args.body) else "not sent")


if __name__ == "__main__":
    main()
