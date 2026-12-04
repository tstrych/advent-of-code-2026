"""The unattended run's journal: timestamped lines on stdout and in logs/auto.log."""

from __future__ import annotations

import datetime as dt

from config.settings import project_root, settings


def log(message: str) -> None:
    """Print with a timestamp and append to logs/auto.log."""
    line = f"{dt.datetime.now(dt.UTC):%Y-%m-%d %H:%M:%SZ} {message}"
    print(line, flush=True)
    log_dir = project_root() / settings().paths.logs
    log_dir.mkdir(exist_ok=True)
    with (log_dir / settings().paths.auto_log).open("a") as log_file:
        log_file.write(f"{line}\n")
