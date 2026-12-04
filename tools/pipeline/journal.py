"""The unattended run's journal: timestamped lines on stdout and in logs/auto.log."""

from __future__ import annotations

import datetime as dt

from tools.common import ROOT

LOG_DIR = ROOT / "logs"
LOG_FILE = "auto.log"


def log(message: str) -> None:
    """Print with a timestamp and append to logs/auto.log."""
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {message}"
    print(line, flush=True)
    LOG_DIR.mkdir(exist_ok=True)
    with (LOG_DIR / LOG_FILE).open("a") as log_file:
        log_file.write(f"{line}\n")
