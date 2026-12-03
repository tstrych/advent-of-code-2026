"""Send a status email over SMTP, reusing the job-radar bot Gmail credentials.

Reads SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASSWORD / MAIL_TO / MAIL_FROM from
(1) the process environment, else (2) the env file named by "smtp_env" in .aoc-auto.json
(default ~/Projects/job-radar/.env). Nothing secret is copied into this repo.

  notify.py "subject" "body"      (test it)
"""

from __future__ import annotations

import json
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path

from tools.common import ROOT

KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "MAIL_TO", "MAIL_FROM")


def config() -> dict:
    p = ROOT / ".aoc-auto.json"
    return json.loads(p.read_text()) if p.exists() else {}


def smtp_settings() -> dict:
    env_file = Path(os.path.expanduser(config().get("smtp_env", "~/Projects/job-radar/.env")))
    vals = {}
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    vals.update({k: os.environ[k] for k in KEYS if os.environ.get(k)})
    if config().get("email"):
        vals["MAIL_TO"] = config()["email"]
    return vals


def send(subject: str, body: str) -> bool:
    s = smtp_settings()
    if not all(s.get(k) for k in ("SMTP_USER", "SMTP_PASSWORD", "MAIL_TO")):
        print(f"[email not configured] {subject}\n{body}", file=sys.stderr)
        return False
    msg = EmailMessage()
    msg["From"] = s.get("MAIL_FROM") or f"AoC bot <{s['SMTP_USER']}>"
    msg["To"] = s["MAIL_TO"]
    msg["Subject"] = subject
    msg.set_content(body)
    host, port = s.get("SMTP_HOST", "smtp.gmail.com"), int(s.get("SMTP_PORT", "465"))
    ctx = ssl.create_default_context()
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ctx, timeout=60) as smtp:
                smtp.login(s["SMTP_USER"], s["SMTP_PASSWORD"])
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=60) as smtp:
                smtp.starttls(context=ctx)
                smtp.login(s["SMTP_USER"], s["SMTP_PASSWORD"])
                smtp.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        print(f"[email failed: {e}] {subject}\n{body}", file=sys.stderr)
        return False
    return True


def main() -> None:
    """CLI entry point: aoc-notify SUBJECT BODY."""
    print("sent" if send(sys.argv[1], sys.argv[2]) else "not sent")


if __name__ == "__main__":
    main()
